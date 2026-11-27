"""Tests for RFC 8628 Device Code Authorization (Keystone-aligned)."""


def test_rfc8628_device_authorization_full_flow_and_deny(client, browser_headers):
    # 0. Metadata advertises device_authorization_endpoint and device_code grant
    meta = client.get("/.well-known/oauth-authorization-server").json()
    assert meta["device_authorization_endpoint"].endswith("/oauth/device_authorization")
    assert "urn:ietf:params:oauth:grant-type:device_code" in meta["grant_types_supported"]

    # 1. Agent initiates device authorization
    start = client.post("/oauth/device_authorization", data={"client_name": "Muse", "scope": "write"})
    assert start.status_code == 200, start.text
    dev = start.json()
    assert len(dev["user_code"]) == 9 and dev["user_code"][4] == "-"
    assert dev["verification_uri"].endswith("/device")
    assert dev["expires_in"] == 600

    # 2. Polling before user approval returns authorization_pending
    pend = client.post("/oauth/token", data={
        "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
        "device_code": dev["device_code"],
        "client_id": dev["client_id"],
    })
    assert pend.status_code == 400 and pend.json()["error"] == "authorization_pending"

    # 3. Human looks up code on /device and approves
    lk = client.get("/oauth/device/lookup", headers=browser_headers, params={"user_code": dev["user_code"].replace("-", "").lower()})
    assert lk.status_code == 200 and lk.json()["client_name"] == "Muse", lk.text

    ap = client.post("/oauth/device/decision", headers=browser_headers, json={
        "user_code": dev["user_code"],
        "scope": "write",
        "decision": "approve",
    })
    assert ap.status_code == 200 and ap.json()["status"] == "approved", ap.text

    # 4. Agent poll succeeds and issues Bearer access + refresh tokens
    tok_res = client.post("/oauth/token", data={
        "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
        "device_code": dev["device_code"],
        "client_id": dev["client_id"],
    })
    assert tok_res.status_code == 200, tok_res.text
    tok = tok_res.json()
    assert tok["access_token"] and tok["refresh_token"]

    # 5. Reusing device_code fails
    again = client.post("/oauth/token", data={
        "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
        "device_code": dev["device_code"],
    })
    assert again.status_code == 400 and again.json()["error"] == "invalid_grant"

    # 6. Access token works on /api/v1/me and refresh token rotates cleanly
    me = client.get("/api/v1/me", headers={"Authorization": f"Bearer {tok['access_token']}"})
    assert me.status_code == 200 and me.json()["kind"] == "oauth"

    ref = client.post("/oauth/token", data={
        "grant_type": "refresh_token",
        "client_id": tok["client_id"],
        "refresh_token": tok["refresh_token"],
    })
    assert ref.status_code == 200 and ref.json()["access_token"] != tok["access_token"]

    # 7. Denied device code returns access_denied
    start2 = client.post("/oauth/device_authorization", json={"client_name": "Rogue"})
    dev2 = start2.json()
    deny = client.post("/oauth/device/decision", headers=browser_headers, json={
        "user_code": dev2["user_code"],
        "scope": "read",
        "decision": "deny",
    })
    assert deny.status_code == 200 and deny.json()["status"] == "denied"
    denied_poll = client.post("/oauth/token", data={
        "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
        "device_code": dev2["device_code"],
    })
    assert denied_poll.status_code == 400 and denied_poll.json()["error"] == "access_denied"
