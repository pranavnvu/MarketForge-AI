"""Authentication and password reset API tests."""

from fastapi.testclient import TestClient

from tests.conftest import register_and_login


def test_register_login_and_me(client: TestClient):
    auth = register_and_login(client, "Alice Founder", "alice@example.com")
    token = auth["access_token"]
    assert auth["user"]["email"] == "alice@example.com"

    # Duplicate email returns 409
    dup = client.post(
        "/api/auth/register",
        json={"name": "Alice Two", "email": "alice@example.com", "password": "StrongPass123!"},
    )
    assert dup.status_code == 409

    # Protected route requires token
    assert client.get("/api/auth/me").status_code == 401

    # Valid token returns profile
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["name"] == "Alice Founder"

    # Bad password rejected
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "wrong-password"},
    )
    assert bad_login.status_code == 401

    # Valid login succeeds
    good_login = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "StrongPass123!"},
    )
    assert good_login.status_code == 200
    assert "access_token" in good_login.json()


def test_forgot_and_reset_password_flow(client: TestClient):
    register_and_login(client, "Bob Marketer", "bob@example.com", "OldPassword1!")

    forgot = client.post("/api/auth/forgot-password", json={"email": "bob@example.com"})
    assert forgot.status_code == 200
    preview_token = forgot.json()["reset_token_preview"]
    assert preview_token

    reset = client.post(
        "/api/auth/reset-password",
        json={"token": preview_token, "new_password": "NewPassword2!"},
    )
    assert reset.status_code == 200

    # Reusing token fails
    reuse = client.post(
        "/api/auth/reset-password",
        json={"token": preview_token, "new_password": "AnotherPassword3!"},
    )
    assert reuse.status_code == 400

    # Old password fails, new password works
    assert (
        client.post(
            "/api/auth/login",
            json={"email": "bob@example.com", "password": "OldPassword1!"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/auth/login",
            json={"email": "bob@example.com", "password": "NewPassword2!"},
        ).status_code
        == 200
    )
