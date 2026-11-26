import asyncio
import base64
import hashlib
import os
import subprocess
import sys
from urllib.parse import parse_qs, urlsplit
import httpx
import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


def _pkce_pair(verifier: str = "test-pkce-code-verifier-with-enough-length-1234567890"):
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).rstrip(b"=").decode("ascii")
    return verifier, challenge


def test_oauth_discovery_and_mcp_www_authenticate(client):
    unauth = client.post("/mcp", json={})
    assert unauth.status_code == 401
    assert "resource_metadata=" in unauth.headers.get("www-authenticate", "")

    prm = client.get("/.well-known/oauth-protected-resource")
    assert prm.status_code == 200
    assert prm.json()["resource"] == "http://localhost:8001/mcp"
    assert prm.json()["authorization_servers"] == ["http://localhost:8001"]

    prm2 = client.get("/.well-known/oauth-protected-resource/mcp")
    assert prm2.status_code == 200

    asm = client.get("/.well-known/oauth-authorization-server")
    assert asm.status_code == 200
    meta = asm.json()
    assert meta["authorization_endpoint"] == "http://localhost:8001/oauth/authorize"
    assert meta["token_endpoint"] == "http://localhost:8001/oauth/token"
    assert meta["registration_endpoint"] == "http://localhost:8001/oauth/register"
    assert "S256" in meta["code_challenge_methods_supported"]


def test_oauth_registration_and_pkce_flow_and_refresh_and_revocation(client, human):
    bad = client.post("/oauth/register", json={"client_name": "Bad", "redirect_uris": ["http://evil.example/cb"]})
    assert bad.status_code == 400

    reg = client.post("/oauth/register", json={
        "client_name": "Codex CLI",
        "redirect_uris": ["http://127.0.0.1:41234/callback"],
        "token_endpoint_auth_method": "none",
    })
    assert reg.status_code == 201, reg.text
    client_id = reg.json()["client_id"]

    verifier, challenge = _pkce_pair()
    redirect_uri = "http://127.0.0.1:41234/callback"

    # Unauthenticated authorize page renders HTML; submit requires human session
    page = client.get("/oauth/authorize")
    assert page.status_code == 200
    assert "MCP" in page.text

    # Deny flow returns access_denied
    denied = human.post("/oauth/authorize", json={
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "scope": "read",
        "state": "xyz123",
        "decision": "deny",
    })
    assert denied.status_code == 200
    deny_qs = parse_qs(urlsplit(denied.json()["redirect_to"]).query)
    assert deny_qs["error"] == ["access_denied"] and deny_qs["state"] == ["xyz123"]

    # Approve flow issues authorization code
    approved = human.post("/oauth/authorize", json={
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "scope": "write",
        "state": "state-abc",
        "decision": "approve",
    })
    assert approved.status_code == 200, approved.text
    app_qs = parse_qs(urlsplit(approved.json()["redirect_to"]).query)
    assert app_qs["state"] == ["state-abc"]
    code = app_qs["code"][0]

    # Wrong verifier fails and consumes code (prevents replay)
    bad_tok = client.post("/oauth/token", data={
        "grant_type": "authorization_code",
        "client_id": client_id,
        "code": code,
        "redirect_uri": redirect_uri,
        "code_verifier": "wrong-verifier-that-is-at-least-43-chars-long-000",
    })
    assert bad_tok.status_code == 400 and bad_tok.json()["error"] == "invalid_grant"

    # Replay of consumed code fails
    replay_tok = client.post("/oauth/token", data={
        "grant_type": "authorization_code",
        "client_id": client_id,
        "code": code,
        "redirect_uri": redirect_uri,
        "code_verifier": verifier,
    })
    assert replay_tok.status_code == 400

    # Issue a fresh code and exchange cleanly
    approved2 = human.post("/oauth/authorize", json={
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "scope": "write",
        "state": "s2",
        "decision": "approve",
    })
    code2 = parse_qs(urlsplit(approved2.json()["redirect_to"]).query)["code"][0]
    tok = client.post("/oauth/token", data={
        "grant_type": "authorization_code",
        "client_id": client_id,
        "code": code2,
        "redirect_uri": redirect_uri,
        "code_verifier": verifier,
    })
    assert tok.status_code == 200, tok.text
    tdata = tok.json()
    assert tdata["token_type"] == "Bearer" and tdata["scope"] == "write"
    access_token = tdata["access_token"]
    refresh_token = tdata["refresh_token"]

    # OAuth access token works on API/MCP but cannot perform human-only actions
    assert client.get("/api/v1/items", headers={"Authorization": f"Bearer {access_token}"}).status_code == 200
    assert client.post("/api/v1/keys", json={"name": "nope"}, headers={"Authorization": f"Bearer {access_token}"}).status_code == 403

    # Refresh token rotation
    ref = client.post("/oauth/token", data={
        "grant_type": "refresh_token",
        "client_id": client_id,
        "refresh_token": refresh_token,
    })
    assert ref.status_code == 200, ref.text
    new_access = ref.json()["access_token"]
    assert new_access != access_token

    # Old refresh token cannot be reused
    assert client.post("/oauth/token", data={
        "grant_type": "refresh_token",
        "client_id": client_id,
        "refresh_token": refresh_token,
    }).status_code == 400

    # Dashboard keys list includes OAuth credentials and supports revocation
    keys_list = human.get("/api/v1/keys").json()
    oauth_rows = [k for k in keys_list if k["kind"] == "oauth" and not k["revoked"]]
    assert len(oauth_rows) >= 1
    assert "token_hash" not in str(keys_list)

    # Revoke via /oauth/revoke
    rev = client.post("/oauth/revoke", data={"token": new_access})
    assert rev.status_code == 200
    assert client.get("/api/v1/items", headers={"Authorization": f"Bearer {new_access}"}).status_code == 401


async def test_mcp_accepts_oauth_bearer_token(human, client):
    reg = client.post("/oauth/register", json={
        "client_name": "Claude Code",
        "redirect_uris": ["http://localhost:51799/cb"],
    }).json()
    verifier, challenge = _pkce_pair()
    approved = human.post("/oauth/authorize", json={
        "client_id": reg["client_id"],
        "redirect_uri": "http://localhost:51799/cb",
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "scope": "write",
        "state": "mcp1",
        "decision": "approve",
    }).json()
    code = parse_qs(urlsplit(approved["redirect_to"]).query)["code"][0]
    access_token = client.post("/oauth/token", data={
        "grant_type": "authorization_code",
        "client_id": reg["client_id"],
        "code": code,
        "redirect_uri": "http://localhost:51799/cb",
        "code_verifier": verifier,
    }).json()["access_token"]

    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8001", "--no-access-log"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=os.environ.copy()
    )
    try:
        async with httpx.AsyncClient(trust_env=False) as probe:
            for _ in range(80):
                try:
                    if (await probe.get("http://localhost:8001/health")).status_code == 200:
                        break
                except httpx.ConnectError:
                    pass
                await asyncio.sleep(0.1)
            else:
                raise AssertionError("MCP test server failed to start")

        async with httpx2.AsyncClient(headers={"Authorization": f"Bearer {access_token}"}, trust_env=False) as http:
            async with streamable_http_client("http://localhost:8001/mcp", http_client=http) as streams:
                async with ClientSession(*streams) as session:
                    await session.initialize()
                    res = await session.call_tool("get_stats", {})
                    assert not res.is_error
                    assert res.structured_content["items"] == 0
    finally:
        server.terminate()
        server.wait(timeout=10)
