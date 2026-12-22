"""Deterministic SEO and content-quality analysis tools for CrewAI agents.

All scores computed here are internal content-quality heuristics based on
keyword coverage, placement, readability, and copy structure. They are NOT
live search engine ranking measurements.
"""

import json
import math
import re
from typing import Any

from pydantic import BaseModel, Field

SCORE_BASIS_DISCLAIMER = (
    "Internal content-quality heuristic based on keyword coverage, placement, "
    "readability, and structure — NOT a live search engine ranking measurement."
)


def _count_syllables(word: str) -> int:
    """Estimate English syllable count for Flesch Reading Ease."""
    cleaned = re.sub(r"[^a-z]", "", word.lower())
    if not cleaned:
        return 0
    if len(cleaned) <= 3:
        return 1
    cleaned = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", cleaned)
    cleaned = re.sub(r"^y", "", cleaned)
    groups = re.findall(r"[aeiouy]{1,2}", cleaned)
    return max(1, len(groups))


def compute_readability(text: str) -> dict[str, Any]:
    """Compute Flesch Reading Ease estimate and human-readable assessment."""
    stripped = re.sub(r"[#*_`>\-\[\]()]", " ", text)
    sentences = [s.strip() for s in re.split(r"[.!?]+", stripped) if len(s.strip()) > 2]
    words = re.findall(r"\b[a-zA-Z][a-zA-Z'-]*\b", stripped)

    word_count = len(words)
    sentence_count = max(1, len(sentences))
    syllable_count = sum(_count_syllables(w) for w in words)

    if word_count == 0:
        return {
            "word_count": 0,
            "sentence_count": 0,
            "avg_words_per_sentence": 0.0,
            "readability_score": 0.0,
            "assessment": "Insufficient text to evaluate readability.",
        }

    avg_words_per_sentence = word_count / sentence_count
    avg_syllables_per_word = syllable_count / word_count
    raw_score = 206.835 - 1.015 * avg_words_per_sentence - 84.6 * avg_syllables_per_word
    score = round(max(0.0, min(100.0, raw_score)), 1)

    if score >= 80:
        assessment = "Very easy to read — punchy and ideal for social media & ads."
    elif score >= 60:
        assessment = "Clear and accessible — well-balanced for general marketing audiences."
    elif score >= 45:
        assessment = "Moderately dense — consider shortening sentences for ad copy."
    else:
        assessment = "Dense reading level — simplify vocabulary and break up long sentences."

    return {
        "word_count": word_count,
        "sentence_count": sentence_count,
        "avg_words_per_sentence": round(avg_words_per_sentence, 1),
        "readability_score": score,
        "assessment": assessment,
    }


def compute_seo_metrics(
    content_text: str,
    target_keywords: list[str],
    threshold: int = 75,
) -> dict[str, Any]:
    """Deterministically evaluate marketing copy against target SEO keywords."""
    normalized_text = re.sub(r"\s+", " ", content_text.lower()).strip()
    keywords = [kw.strip() for kw in target_keywords if kw and kw.strip()]
    # Deduplicate preserving order
    seen: set[str] = set()
    unique_keywords: list[str] = []
    for kw in keywords:
        low = kw.lower()
        if low not in seen:
            seen.add(low)
            unique_keywords.append(kw)

    keyword_coverage: dict[str, int] = {}
    missing_keywords: list[str] = []
    for kw in unique_keywords:
        pattern = r"\b" + re.escape(kw.lower()) + r"\b"
        count = len(re.findall(pattern, normalized_text))
        keyword_coverage[kw] = count
        if count == 0:
            missing_keywords.append(kw)

    total_kw = len(unique_keywords)
    covered_kw = total_kw - len(missing_keywords)
    coverage_pct = round((covered_kw / total_kw) * 100.0, 1) if total_kw > 0 else 0.0

    # Check headline / opening placement (first 250 chars and markdown headings)
    opening_slice = normalized_text[:300]
    headings = " ".join(re.findall(r"(?m)^#{1,3}\s+(.+)$", content_text)).lower()
    keywords_in_headings = sum(
        1 for kw in unique_keywords if kw.lower() in headings or kw.lower() in opening_slice
    )
    placement_ratio = (keywords_in_headings / total_kw) if total_kw > 0 else 0.0

    readability = compute_readability(content_text)
    word_count = readability["word_count"]
    readability_score = readability["readability_score"]

    # Weighted internal content-quality heuristic (0-100):
    # - Keyword coverage: 45 pts
    # - Early/heading placement: 15 pts
    # - Readability: 20 pts
    # - Content depth/structure: 20 pts
    coverage_pts = (coverage_pct / 100.0) * 45.0
    placement_pts = min(1.0, placement_ratio * 1.8) * 15.0
    readability_pts = min(1.0, readability_score / 70.0) * 20.0
    has_headings = bool(re.search(r"(?m)^#{1,3}\s+", content_text))
    has_cta = bool(
        re.search(
            r"\b(shop|discover|try|start|get|claim|learn|book|join|explore|order|buy|sign up|subscribe)\b",
            normalized_text,
        )
    )
    depth_pts = min(12.0, math.log1p(word_count) / math.log1p(450) * 12.0)
    structure_pts = depth_pts + (4.0 if has_headings else 0.0) + (4.0 if has_cta else 0.0)
    seo_score = round(
        max(0.0, min(100.0, coverage_pts + placement_pts + readability_pts + structure_pts)),
        1,
    )

    issues: list[str] = []
    recommendations: list[str] = []

    if missing_keywords:
        issues.append(
            f"Missing {len(missing_keywords)} target keyword(s): {', '.join(missing_keywords[:6])}."
        )
        recommendations.append(
            f"Naturally integrate missing keywords ({', '.join(missing_keywords[:6])}) "
            "into captions, headlines, and the product description."
        )
    if total_kw > 0 and keywords_in_headings < max(1, total_kw // 3):
        issues.append("Low keyword presence in headings or opening hook.")
        recommendations.append(
            "Place primary keywords inside Google Ads headlines, product title headings, "
            "and the first two lines of social captions."
        )
    if readability_score < 55 and word_count > 30:
        issues.append(f"Readability score ({readability_score}/100) is lower than ideal for ad copy.")
        recommendations.append("Use shorter, punchier sentences and active verbs to lift readability above 60.")
    if not has_cta:
        issues.append("No clear call-to-action (CTA) detected across the copy.")
        recommendations.append("Add explicit action-oriented CTAs (e.g., 'Shop Now', 'Start Free Trial').")
    if word_count < 150:
        issues.append(f"Generated copy is relatively brief ({word_count} words).")
        recommendations.append("Expand product benefits, social proof cues, and ad variations.")

    # Detect potential keyword stuffing (>4.5% of total words for a single keyword)
    if word_count >= 60:
        for kw, count in keyword_coverage.items():
            kw_words = max(1, len(kw.split()))
            density = (count * kw_words / word_count) * 100.0
            if density > 5.0 and count >= 4:
                issues.append(f"Potential keyword stuffing detected for '{kw}' ({density:.1f}% density).")
                recommendations.append(f"Reduce repetition of '{kw}' and vary phrasing with synonyms.")

    audit_status = "approved" if seo_score >= threshold else "needs_revision"

    return {
        "seo_score": seo_score,
        "keyword_coverage": keyword_coverage,
        "keyword_coverage_percent": coverage_pct,
        "readability_score": readability_score,
        "readability_assessment": readability["assessment"],
        "missing_keywords": missing_keywords,
        "issues": issues,
        "recommendations": recommendations,
        "audit_status": audit_status,
        "word_count": word_count,
        "score_basis": SCORE_BASIS_DISCLAIMER,
    }


class KeywordAuditInput(BaseModel):
    content_text: str = Field(..., description="Full marketing copy text to evaluate.")
    target_keywords: list[str] = Field(..., description="List of target SEO keywords.")


class ReadabilityInput(BaseModel):
    text: str = Field(..., description="Text passage to score for readability.")


def create_keyword_audit_tool():
    """Lazily instantiate the CrewAI KeywordAuditTool (avoids heavy import on API boot)."""
    from crewai.tools import BaseTool

    class KeywordAuditTool(BaseTool):
        name: str = "keyword_and_seo_analyzer"
        description: str = (
            "Deterministically analyzes marketing copy for keyword coverage, heading/opening placement, "
            "readability (Flesch Reading Ease), CTA presence, potential keyword stuffing, and returns "
            "an internal content-quality score (0-100) plus specific issues and recommendations."
        )
        args_schema: type[BaseModel] = KeywordAuditInput

        def _run(self, content_text: str, target_keywords: list[str]) -> str:
            result = compute_seo_metrics(content_text=content_text, target_keywords=target_keywords)
            return json.dumps(result, indent=2)

    return KeywordAuditTool()


def create_readability_tool():
    """Lazily instantiate the CrewAI ReadabilityTool (avoids heavy import on API boot)."""
    from crewai.tools import BaseTool

    class ReadabilityTool(BaseTool):
        name: str = "readability_analyzer"
        description: str = (
            "Computes word count, sentence count, average words per sentence, and a Flesch Reading Ease "
            "estimate (0-100) for marketing copy."
        )
        args_schema: type[BaseModel] = ReadabilityInput

        def _run(self, text: str) -> str:
            return json.dumps(compute_readability(text), indent=2)

    return ReadabilityTool()
