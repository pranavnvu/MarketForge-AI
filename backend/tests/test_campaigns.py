"""Campaign CRUD, file registry, task tracking, export, and user isolation tests."""

from fastapi.testclient import TestClient

from tests.conftest import register_and_login

SAMPLE_BRIEF = {
    "brand_name": "UrbanWear",
    "product_name": "AeroFlex Hoodie",
    "product_description": "Lightweight recycled-cotton streetwear hoodie built for city commuters.",
    "target_audience": "Gen Z and millennial urban professionals aged 20-34",
    "target_location": "United States",
    "marketing_objectives": "Drive online launch sales and grow Instagram engagement",
    "campaign_budget": "$5,000",
    "preferred_platforms": ["Instagram", "Facebook", "Google Ads", "Email"],
    "brand_tone": "Bold, minimal, and authentic",
    "campaign_duration": "30 days",
    "additional_instructions": "Highlight sustainability and limited-edition launch colors.",
}


def test_campaign_lifecycle_and_user_isolation(client: TestClient):
    alice = register_and_login(client, "Alice", "alice@urban.io")
    bob = register_and_login(client, "Bob", "bob@other.io")
    alice_headers = {"Authorization": f"Bearer {alice['access_token']}"}
    bob_headers = {"Authorization": f"Bearer {bob['access_token']}"}

    # Create campaign
    created = client.post("/api/campaigns", json=SAMPLE_BRIEF, headers=alice_headers)
    assert created.status_code == 201, created.text
    campaign = created.json()
    cid = campaign["id"]
    assert campaign["brand_name"] == "UrbanWear"
    assert campaign["task_count"] == 3  # Strategist, Copywriter, SEO Reviewer seeded

    # User B cannot access User A's campaign
    assert client.get(f"/api/campaigns/{cid}", headers=bob_headers).status_code == 404
    assert client.delete(f"/api/campaigns/{cid}", headers=bob_headers).status_code == 404

    # List & update tasks
    tasks = client.get(f"/api/campaigns/{cid}/tasks", headers=alice_headers).json()
    assert len(tasks) == 3
    first_task = tasks[0]
    upd_task = client.put(
        f"/api/tasks/{first_task['id']}",
        json={"task_status": "in_progress"},
        headers=alice_headers,
    )
    assert upd_task.status_code == 200
    assert upd_task.json()["task_status"] == "in_progress"
    assert (
        client.put(
            f"/api/tasks/{first_task['id']}",
            json={"task_status": "completed"},
            headers=bob_headers,
        ).status_code
        == 404
    )

    # Create, read, update, export, and delete Markdown file
    file_resp = client.post(
        f"/api/campaigns/{cid}/files",
        json={"filename": "strategy.md", "file_content": "# Strategy\nLaunch bold."},
        headers=alice_headers,
    )
    assert file_resp.status_code == 201
    fid = file_resp.json()["id"]

    assert client.get(f"/api/files/{fid}", headers=bob_headers).status_code == 404

    edited = client.put(
        f"/api/files/{fid}",
        json={"file_content": "# Strategy\nUpdated positioning."},
        headers=alice_headers,
    )
    assert edited.status_code == 200
    assert "Updated positioning." in edited.json()["file_content"]

    # PDF & ZIP exports return binary files
    pdf = client.get(f"/api/campaigns/{cid}/export/pdf", headers=alice_headers)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")

    z = client.get(f"/api/campaigns/{cid}/export/zip", headers=alice_headers)
    assert z.status_code == 200
    assert z.headers["content-type"] == "application/zip"

    # Usage endpoint returns empty real summary
    usage = client.get("/api/usage", headers=alice_headers)
    assert usage.status_code == 200
    assert usage.json()["total_executions"] == 0
    assert usage.json()["total_estimated_cost"] is None

    # Delete file and campaign
    assert client.delete(f"/api/files/{fid}", headers=alice_headers).status_code == 204
    assert client.delete(f"/api/campaigns/{cid}", headers=alice_headers).status_code == 204
    assert client.get(f"/api/campaigns/{cid}", headers=alice_headers).status_code == 404
