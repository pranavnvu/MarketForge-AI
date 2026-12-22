"""Tests for Revision Notes workspace chat context loading and file edits."""

from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from tests.conftest import register_and_login


def test_chat_loads_all_campaign_files_without_truncation(client: TestClient):
    auth = register_and_login(client, "Chat User", "chat@example.com")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    created = client.post(
        "/api/campaigns",
        json={
            "brand_name": "Solace Coffee",
            "product_name": "Cold Brew Concentrate",
            "product_description": "Organic cold brew concentrate made for quick iced coffee.",
            "target_audience": "Daily iced coffee drinkers",
            "marketing_objectives": "Grow launch orders",
        },
        headers=headers,
    )
    assert created.status_code == 201
    cid = created.json()["id"]

    # Seed all 7 campaign files, making strategy.md and seo_audit.md > 1,800 chars
    long_strategy_tail = "UNIQUE_STRATEGY_END_MARKER"
    long_audit_tail = "UNIQUE_AUDIT_END_MARKER"
    files_payload = {
        "facebook_ads.md": "# Facebook Ads\nSmooth cold brew.",
        "google_ads.md": "# Google Ads\nOrganic iced coffee.",
        "instagram_captions.md": "# Instagram Captions\nPour over ice.",
        "marketing_emails.md": "# Emails\nTry cold brew today.",
        "product_description.md": "# Product\nSmooth cold brew concentrate.",
        "seo_audit.md": "# SEO Audit\n" + ("a" * 2100) + f"\n{long_audit_tail}",
        "strategy.md": (
            "# Strategy\n"
            + ("b" * 2100)
            + f"\n{long_strategy_tail}\n"
            + "## Target SEO Keywords\n- `cold brew`\n- `iced coffee`\n"
        ),
    }
    for fname, content in files_payload.items():
        resp = client.post(
            f"/api/campaigns/{cid}/files",
            json={"filename": fname, "file_content": content},
            headers=headers,
        )
        assert resp.status_code == 201, resp.text

    fake_llm = MagicMock()
    fake_llm.call.return_value = {
        "content": (
            "Updated Instagram captions with both keywords.\n\n"
            "<<<FILE:instagram_captions.md>>>\n"
            "# Instagram Captions\n"
            "Try our smooth cold brew and iced coffee today. Shop now!\n"
            "<<<END_FILE>>>"
        ),
        "usage": {"prompt_tokens": 500, "completion_tokens": 80},
    }

    with patch(
        "app.services.chat_service.build_crew_llm_with_fallback",
        return_value=(fake_llm, "openai", "gpt-4o-mini"),
    ):
        res = client.post(
            f"/api/campaigns/{cid}/chat",
            json={"message": "Rewrite instagram_captions.md to include cold brew and iced coffee."},
            headers=headers,
        )

    assert res.status_code == 200, res.text
    sent_messages = fake_llm.call.call_args[0][0]
    context_msg = sent_messages[1]["content"]

    # All 7 files including strategy.md must be included in full
    for fname in files_payload:
        assert f"### FILE: {fname}" in context_msg
    assert long_strategy_tail in context_msg
    assert long_audit_tail in context_msg

    # Verify the requested file update was applied and SEO report updated
    updated_files = res.json()["updated_files"]
    assert [f["filename"] for f in updated_files] == ["instagram_captions.md"]
    assert "Shop now!" in updated_files[0]["file_content"]

    seo_res = client.get(f"/api/campaigns/{cid}/seo-report", headers=headers)
    assert seo_res.status_code == 200
    assert seo_res.json()["latest"] is not None
    assert seo_res.json()["latest"]["keyword_coverage_percent"] == 100.0
