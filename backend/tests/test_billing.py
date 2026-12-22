"""Tests for token balance deductions, 402 gating, Stripe billing, and LLM fallback."""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.llm import build_crew_llm_with_fallback, get_provider_chain
from app.models.entities import UsageLedger, User
from tests.conftest import register_and_login


def test_token_balance_deduction_and_402_gate(client: TestClient):
    auth = register_and_login(client, "Billing User", "billing@example.com")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}
    user_id = auth["user"]["id"]

    # Initial usage summary exposes full free allowance
    u1 = client.get("/api/usage", headers=headers)
    assert u1.status_code == 200, u1.text
    b1 = u1.json()["balance"]
    assert b1["free_input_remaining"] == settings.FREE_INPUT_TOKENS
    assert b1["free_output_remaining"] == settings.FREE_OUTPUT_TOKENS
    assert b1["can_generate"] is True
    assert len(u1.json()["packs"]) == 3

    # Create a campaign
    camp = client.post(
        "/api/campaigns",
        json={
            "brand_name": "TestBrand",
            "product_name": "Widget",
            "product_description": "A clean minimal widget for daily work.",
            "target_audience": "Designers",
            "marketing_objectives": "Drive signups",
        },
        headers=headers,
    )
    assert camp.status_code == 201
    cid = camp.json()["id"]

    # Inject UsageLedger rows directly through overridden DB dependency to exhaust free allowance
    from app.core.database import get_db
    from app.main import app

    db_gen = app.dependency_overrides[get_db]()
    db = next(db_gen)
    try:
        db.add(
            UsageLedger(
                user_id=user_id,
                campaign_id=cid,
                provider="openai",
                model="gpt-4o-mini",
                input_tokens=settings.FREE_INPUT_TOKENS,
                output_tokens=settings.FREE_OUTPUT_TOKENS,
                estimated_cost=0.0225,
            )
        )
        db.commit()
    finally:
        db.close()

    # Balance should now be exhausted
    bal = client.get("/api/billing/balance", headers=headers).json()
    assert bal["total_input_remaining"] == 0
    assert bal["total_output_remaining"] == 0
    assert bal["free_tokens_exhausted"] is True
    assert bal["can_generate"] is False

    # Both generation and chat must return 402 Payment Required
    gen = client.post(f"/api/campaigns/{cid}/generate", headers=headers)
    assert gen.status_code == 402
    chat = client.post(
        f"/api/campaigns/{cid}/chat",
        json={"message": "Tighten the hook"},
        headers=headers,
    )
    assert chat.status_code == 402


def test_stripe_checkout_and_idempotent_verify(client: TestClient):
    auth = register_and_login(client, "Buyer", "buyer@example.com")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    fake_session = SimpleNamespace(
        id="cs_test_mock_12345",
        url="https://checkout.stripe.com/pay/cs_test_mock_12345",
        payment_status="paid",
        payment_intent="pi_test_999",
        status="complete",
    )

    with (
        patch.object(settings, "STRIPE_SECRET_KEY", "sk_test_fake_key_for_pytest"),
        patch("stripe.checkout.Session.create", return_value=fake_session),
        patch("stripe.checkout.Session.retrieve", return_value=fake_session),
    ):
        checkout = client.post(
            "/api/billing/checkout",
            json={"pack_id": "starter"},
            headers=headers,
        )
        assert checkout.status_code == 200, checkout.text
        assert checkout.json()["session_id"] == "cs_test_mock_12345"

        # Verify once -> credits starter pack (+100k in / +50k out)
        v1 = client.get(
            "/api/billing/verify",
            params={"session_id": "cs_test_mock_12345"},
            headers=headers,
        )
        assert v1.status_code == 200
        assert v1.json()["status"] == "paid"

        # Verify twice -> idempotent, NO double credit!
        v2 = client.get(
            "/api/billing/verify",
            params={"session_id": "cs_test_mock_12345"},
            headers=headers,
        )
        assert v2.status_code == 200

    bal = client.get("/api/billing/balance", headers=headers).json()
    assert bal["purchased_input_tokens"] == 300_000
    assert bal["purchased_output_tokens"] == 300_000
    assert bal["total_input_remaining"] == settings.FREE_INPUT_TOKENS + 300_000


def test_llm_fallback_chain_selects_alternate_provider():
    with (
        patch.object(settings, "LLM_PROVIDER", "ollama"),
        patch.object(settings, "LLM_FALLBACK_PROVIDERS", ["openai", "gemini"]),
        patch.object(settings, "OPENAI_API_KEY", "sk-real-test-key"),
        patch.object(settings, "GEMINI_API_KEY", ""),
        patch("app.core.llm._is_ollama_reachable", return_value=False),
        patch("app.core.llm.build_crew_llm", return_value=MagicMock()) as mock_build,
    ):
        chain = get_provider_chain()
        assert chain == ["ollama", "openai", "gemini"]
        _llm, resolved_provider, resolved_model = build_crew_llm_with_fallback()
        assert resolved_provider == "openai"
        assert resolved_model == settings.OPENAI_MODEL
        mock_build.assert_called_once()
