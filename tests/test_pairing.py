"""Tests for one-time authorization code (pairing code) OAuth flow."""


def test_pairing_code_issue_exchange_single_use_and_refresh(client, browser_headers):
    # 1. Human creates a one-time authorization code
    r = client.post("/api/v1/oauth/pairing-codes", headers=browser_headers, json={"name": "Muse", "scope": "write"})
    assert r.status_code == 201, r.text
    data = r.json()
    code = data["code"]
    assert code.startswith("FM-")
    assert data["expires_in"] == 300

    # 2. Agent exchanges the one-time code for OAuth access + refresh tokens
    ex = client.post("/oauth/exchange-code", json={"code": code.lower()})
    assert ex.status_code == 200, ex.text
    tok = ex.json()
    assert tok["token_type"] == "Bearer"
    assert tok["access_token"]
    assert tok["refresh_token"]
    assert tok["client_id"].startswith("pair_")

    # 3. Reusing the same code fails immediately
    ex2 = client.post("/oauth/exchange-code", json={"code": code})
    assert ex2.status_code == 400

    # 4. Access token works on protected /api/v1/me
    me = client.get("/api/v1/me", headers={"Authorization": f"Bearer {tok['access_token']}"})
    assert me.status_code == 200, me.text
    assert me.json()["kind"] == "oauth"

    # 5. Refresh token rotates cleanly via standard /oauth/token
    ref = client.post("/oauth/token", data={
        "grant_type": "refresh_token",
        "client_id": tok["client_id"],
        "refresh_token": tok["refresh_token"],
    })
    assert ref.status_code == 200, ref.text
    assert ref.json()["access_token"] != tok["access_token"]
