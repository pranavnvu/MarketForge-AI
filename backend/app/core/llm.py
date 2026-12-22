"""Extensible LLM provider factory with alternate fallback support and real token tracking.

Supports Ollama (local), OpenAI, and Google Gemini cleanly. When the primary
provider is unavailable (for example, Ollama is not running locally), the factory
automatically falls back to the first configured alternate provider in
LLM_FALLBACK_PROVIDERS (e.g. OpenAI or Gemini) so the app keeps working.
"""

from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Published reference prices (USD per 1M tokens) used only when a provider
# reports exact token counts AND the model is present in this table.
# Unknown models return None instead of inventing an estimate.
MODEL_PRICING_PER_MILLION: dict[str, tuple[float, float]] = {
    "gpt-4o": (2.50, 10.00),
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4.1": (2.00, 8.00),
    "gpt-4.1-mini": (0.40, 1.60),
    "gpt-4.1-nano": (0.10, 0.40),
    "o3-mini": (1.10, 4.40),
    "gemini-2.0-flash": (0.10, 0.40),
    "gemini-1.5-flash": (0.075, 0.30),
    "gemini-1.5-pro": (1.25, 5.00),
}


class LLMConfigurationError(RuntimeError):
    """Raised when no configured LLM provider is available."""


@dataclass(frozen=True)
class LLMUsageSnapshot:
    """Real usage data reported by an LLM/CrewAI execution (None when unavailable)."""

    provider: str
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    estimated_cost: float | None = None


def get_provider_chain(primary: str | None = None) -> list[str]:
    """Return ordered, deduplicated provider candidates: primary first, then alternates."""
    ordered: list[str] = []
    candidates = [primary or settings.LLM_PROVIDER, *settings.LLM_FALLBACK_PROVIDERS]
    for item in candidates:
        p = item.lower().strip()
        if p in ("ollama", "openai", "gemini") and p not in ordered:
            ordered.append(p)
    return ordered


def _is_ollama_reachable(base_url: str, timeout: float = 0.8) -> bool:
    """Quickly verify whether a local Ollama server is accepting connections."""
    try:
        res = httpx.get(f"{base_url.rstrip('/')}/api/tags", timeout=timeout)
        return res.status_code < 500
    except Exception:
        return False


def build_crew_llm(
    provider: str | None = None,
    model: str | None = None,
    temperature: float = 0.4,
):
    """Construct a CrewAI LLM instance for a specific provider."""
    from crewai import LLM

    selected_provider = (provider or settings.LLM_PROVIDER).lower().strip()

    if selected_provider == "openai":
        api_key = settings.OPENAI_API_KEY
        if not api_key or api_key.startswith("sk-your-"):
            raise LLMConfigurationError(
                "OPENAI_API_KEY is not configured. Add a valid OpenAI API key to backend/.env."
            )
        selected_model = model or settings.OPENAI_MODEL
        return LLM(
            model=selected_model,
            api_key=api_key,
            temperature=temperature,
        )

    if selected_provider == "gemini":
        api_key = settings.GEMINI_API_KEY
        if not api_key or api_key.startswith("your-"):
            raise LLMConfigurationError(
                "GEMINI_API_KEY is not configured. Add a valid Gemini API key to backend/.env."
            )
        selected_model = model or settings.GEMINI_MODEL
        if "/" not in selected_model:
            selected_model = f"gemini/{selected_model}"
        return LLM(
            model=selected_model,
            api_key=api_key,
            temperature=temperature,
        )

    if selected_provider == "ollama":
        if not settings.OLLAMA_BASE_URL:
            raise LLMConfigurationError("OLLAMA_BASE_URL is not configured.")
        selected_model = model or settings.OLLAMA_MODEL
        if "/" not in selected_model:
            selected_model = f"ollama/{selected_model}"
        return LLM(
            model=selected_model,
            base_url=settings.OLLAMA_BASE_URL,
            temperature=temperature,
        )

    raise LLMConfigurationError(
        f"Unsupported LLM_PROVIDER '{selected_provider}'. Expected one of: ollama, openai, gemini."
    )


def build_crew_llm_with_fallback(
    provider: str | None = None,
    model: str | None = None,
    temperature: float = 0.4,
) -> tuple[Any, str, str]:
    """Return (llm, resolved_provider, resolved_model), falling back to OpenAI/Gemini if needed."""
    errors: list[str] = []
    chain = get_provider_chain(primary=provider)

    for idx, candidate in enumerate(chain):
        candidate_model = model if idx == 0 and model else settings.model_for_provider(candidate)

        if not settings.is_provider_configured(candidate):
            errors.append(f"{candidate}: not configured")
            continue

        if candidate == "ollama" and not _is_ollama_reachable(settings.OLLAMA_BASE_URL):
            errors.append(f"ollama: unreachable at {settings.OLLAMA_BASE_URL}")
            logger.warning(
                "Primary Ollama server at %s is unreachable; trying alternate providers (%s).",
                settings.OLLAMA_BASE_URL,
                ", ".join(chain[idx + 1 :]) or "none",
            )
            continue

        try:
            llm = build_crew_llm(
                provider=candidate,
                model=candidate_model,
                temperature=temperature,
            )
            if idx > 0:
                logger.info("Using alternate LLM provider '%s' (%s).", candidate, candidate_model)
            return llm, candidate, candidate_model
        except Exception as exc:
            errors.append(f"{candidate}: {exc}")

    detail = "; ".join(errors) if errors else "no providers configured"
    raise LLMConfigurationError(
        f"No LLM provider is currently available ({detail}). "
        "Start Ollama locally or set OPENAI_API_KEY / GEMINI_API_KEY in backend/.env."
    )


def estimate_cost(
    provider: str,
    model: str,
    input_tokens: int | None,
    output_tokens: int | None,
) -> float | None:
    """Estimate USD cost only when exact token counts and reference pricing exist.

    Returns None whenever provider data or pricing is unavailable — never fabricates costs.
    """
    if input_tokens is None or output_tokens is None:
        return None
    if provider.lower() == "ollama":
        return 0.0

    normalized = model.split("/")[-1].strip().lower()
    pricing = MODEL_PRICING_PER_MILLION.get(normalized)
    if pricing is None:
        return None

    in_rate, out_rate = pricing
    cost = (input_tokens / 1_000_000) * in_rate + (output_tokens / 1_000_000) * out_rate
    return round(cost, 6)


def extract_token_usage(
    crew_output: Any,
    provider: str | None = None,
    model: str | None = None,
) -> LLMUsageSnapshot:
    """Extract real token usage metrics from a CrewAI CrewOutput object."""
    active_provider = (provider or settings.LLM_PROVIDER).lower()
    active_model = model or settings.model_for_provider(active_provider)

    token_usage = getattr(crew_output, "token_usage", None)
    input_tokens: int | None = None
    output_tokens: int | None = None

    if token_usage is not None:
        if isinstance(token_usage, dict):
            raw_in = token_usage.get("prompt_tokens")
            raw_out = token_usage.get("completion_tokens")
        else:
            raw_in = getattr(token_usage, "prompt_tokens", None)
            raw_out = getattr(token_usage, "completion_tokens", None)

        if isinstance(raw_in, int) and raw_in > 0:
            input_tokens = raw_in
        if isinstance(raw_out, int) and raw_out > 0:
            output_tokens = raw_out

    cost = estimate_cost(active_provider, active_model, input_tokens, output_tokens)
    return LLMUsageSnapshot(
        provider=active_provider,
        model=active_model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        estimated_cost=cost,
    )


def aggregate_usage(
    records: list[dict[str, Any]], provider: str, model: str
) -> LLMUsageSnapshot:
    """Aggregate real token usage records without inventing missing values."""
    input_vals = [r["input_tokens"] for r in records if isinstance(r.get("input_tokens"), int)]
    output_vals = [r["output_tokens"] for r in records if isinstance(r.get("output_tokens"), int)]

    total_in = sum(input_vals) if input_vals else None
    total_out = sum(output_vals) if output_vals else None
    total_cost = estimate_cost(provider, model, total_in, total_out)
    return LLMUsageSnapshot(
        provider=provider,
        model=model,
        input_tokens=total_in,
        output_tokens=total_out,
        estimated_cost=total_cost,
    )


def get_llm_status() -> dict[str, Any]:
    """Return non-secret LLM provider metadata for the frontend."""
    return {
        "active_provider": settings.LLM_PROVIDER,
        "active_model": settings.active_model,
        "fallback_providers": settings.LLM_FALLBACK_PROVIDERS,
        "is_configured": settings.is_llm_configured,
        "max_revision_attempts": settings.MAX_REVISION_ATTEMPTS,
        "seo_approval_threshold": settings.SEO_APPROVAL_THRESHOLD,
        "providers": [
            {
                "id": "ollama",
                "name": "Ollama (Local)",
                "model": settings.OLLAMA_MODEL,
                "configured": settings.is_provider_configured("ollama"),
                "status": "primary" if settings.LLM_PROVIDER == "ollama" else "alternate",
            },
            {
                "id": "openai",
                "name": "OpenAI",
                "model": settings.OPENAI_MODEL,
                "configured": settings.is_provider_configured("openai"),
                "status": "primary" if settings.LLM_PROVIDER == "openai" else "alternate",
            },
            {
                "id": "gemini",
                "name": "Google Gemini",
                "model": settings.GEMINI_MODEL,
                "configured": settings.is_provider_configured("gemini"),
                "status": "primary" if settings.LLM_PROVIDER == "gemini" else "alternate",
            },
        ],
    }
