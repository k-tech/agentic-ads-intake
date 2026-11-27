import base64
import hashlib
import secrets
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlencode, urlsplit, urlunsplit
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from app.auth import digest, issue, principal, require_human
from app.config import config
from app.models import Audit, Credential, OAuthClient, OAuthCode, Session, now

router = APIRouter()
STATIC = Path(__file__).parent / "static"


def _db_session():
    with Session.begin() as db:
        yield db


def _base_url():
    return config().public_url.rstrip("/")


def _oauth_error(status: int, error: str, description: str):
    return JSONResponse(
        {"error": error, "error_description": description},
        status_code=status,
        headers={"Cache-Control": "no-store"},
    )


def _valid_redirect_uri(uri: str) -> bool:
    try:
        parts = urlsplit(uri)
    except ValueError:
        return False
    if parts.fragment:
        return False
    if parts.scheme == "https" and parts.netloc:
        return True
    if parts.scheme == "http" and parts.hostname in {"localhost", "127.0.0.1", "::1"}:
        return True
    return False


def _redirect_matches(registered: list[str], candidate: str) -> bool:
    if candidate in registered:
        return True
    try:
        cand = urlsplit(candidate)
    except ValueError:
        return False
    if cand.scheme != "http" or cand.hostname not in {"localhost", "127.0.0.1", "::1"} or cand.fragment:
        return False
    for reg in registered:
        r = urlsplit(reg)
        if r.scheme == cand.scheme and r.hostname == cand.hostname and r.path == cand.path:
            return True
    return False


def _normalize_scope(raw_scope: str | None) -> str:
    if not raw_scope or not raw_scope.strip():
        return "write"
    tokens = {tok for tok in raw_scope.split() if tok}
    if not tokens.issubset({"read", "write"}):
        raise HTTPException(400, "不支持的授权范围（仅支持 read 或 write）")
    return "write" if "write" in tokens else "read"


def _append_query(uri: str, params: dict[str, str]) -> str:
    parts = urlsplit(uri)
    existing = parts.query
    added = urlencode({k: v for k, v in params.items() if v is not None and v != ""})
    query = f"{existing}&{added}" if existing and added else (existing or added)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, query, ""))


def _validate_authorize_params(
    db,
    *,
    response_type: str,
    client_id: str,
    redirect_uri: str,
    code_challenge: str,
    code_challenge_method: str,
    scope: str | None,
    resource: str | None = None,
):
    if response_type != "code":
        raise HTTPException(400, "仅支持 response_type=code（授权码模式）")
    client = db.scalar(select(OAuthClient).where(OAuthClient.client_id == client_id))
    if client is None:
        raise HTTPException(400, "未知的 OAuth 客户端")
    if not redirect_uri or not _redirect_matches(client.redirect_uris or [], redirect_uri):
        raise HTTPException(400, "redirect_uri 未在该客户端注册")
    if code_challenge_method != "S256" or not (43 <= len(code_challenge or "") <= 128):
        raise HTTPException(400, "必须提供有效的 PKCE S256 code_challenge")
    if resource:
        expected = f"{_base_url()}/mcp"
        if resource.rstrip("/") not in {expected, _base_url()}:
            raise HTTPException(400, "不支持的 resource 参数")
    normalized_scope = _normalize_scope(scope)
    return client, normalized_scope


class RegisterClientInput(BaseModel):
    model_config = ConfigDict(extra="ignore")
    client_name: str = Field(default="MCP Client", min_length=1, max_length=200)
    redirect_uris: list[str] = Field(min_length=1, max_length=20)
    token_endpoint_auth_method: str = Field(default="none")


class AuthorizeDecisionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    client_id: str = Field(min_length=1, max_length=80)
    redirect_uri: str = Field(min_length=1, max_length=2048)
    code_challenge: str = Field(min_length=43, max_length=128)
    code_challenge_method: str = Field(default="S256")
    scope: str = Field(default="write")
    state: str = Field(default="", max_length=512)
    resource: str | None = Field(default=None, max_length=512)
    decision: str = Field(pattern=r"^(approve|deny)$")


class PairingCodeInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(default="Agent", min_length=1, max_length=100)
    scope: str = Field(default="write", pattern=r"^(read|write)$")


class PairingExchangeInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=6, max_length=128)
    client_name: str | None = Field(default=None, min_length=1, max_length=100)


_PAIRING_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def _generate_pairing_code() -> str:
    chars = "".join(secrets.choice(_PAIRING_ALPHABET) for _ in range(12))
    return f"FM-{chars[:4]}-{chars[4:8]}-{chars[8:12]}"


def _exchange_pairing_code(db, raw_code: str, override_name: str | None = None):
    normalized = raw_code.strip().upper()
    code_row = db.scalar(select(OAuthCode).where(
        OAuthCode.code_hash == digest(normalized),
        OAuthCode.code_challenge_method == "pairing",
    ).with_for_update())
    if code_row is None or code_row.used_at is not None or code_row.expires_at <= now():
        return _oauth_error(400, "invalid_grant", "授权码无效、已过期或已使用")
    client = db.scalar(select(OAuthClient).where(OAuthClient.client_id == code_row.client_id))
    if client is None:
        return _oauth_error(400, "invalid_client", "授权码关联的客户端不存在")
    if override_name and override_name.strip():
        client.client_name = override_name.strip()[:100]
    code_row.used_at = now()
    cred_name = f"oauth:{client.client_name}"[:100]
    access_row, access_token = issue(db, code_row.owner, cred_name, kind="oauth", scope=code_row.scope, hours=12)
    refresh_row, refresh_token = issue(db, code_row.owner, cred_name, kind="oauth_refresh", scope=code_row.scope, hours=24 * 30)
    db.add(Audit(
        actor=f"{code_row.owner}:oauth:{client.client_name}",
        action="oauth.pairing_exchange",
        entity_id=access_row.id,
        snapshot={"client_id": client.client_id, "client_name": client.client_name, "scope": code_row.scope, "refresh_id": refresh_row.id},
    ))
    return JSONResponse({
        "access_token": access_token,
        "token_type": "Bearer",
        "expires_in": 12 * 3600,
        "refresh_token": refresh_token,
        "client_id": client.client_id,
        "scope": code_row.scope,
        "token_endpoint": f"{_base_url()}/oauth/token",
    }, headers={"Cache-Control": "no-store"})


@router.get("/.well-known/oauth-protected-resource")
@router.get("/.well-known/oauth-protected-resource/mcp")
def protected_resource_metadata():
    base = _base_url()
    return {
        "resource": f"{base}/mcp",
        "authorization_servers": [base],
        "scopes_supported": ["read", "write"],
        "bearer_methods_supported": ["header"],
    }


@router.get("/.well-known/oauth-authorization-server")
@router.get("/.well-known/openid-configuration")
def authorization_server_metadata():
    base = _base_url()
    return {
        "issuer": base,
        "authorization_endpoint": f"{base}/oauth/authorize",
        "token_endpoint": f"{base}/oauth/token",
        "registration_endpoint": f"{base}/oauth/register",
        "revocation_endpoint": f"{base}/oauth/revoke",
        "response_types_supported": ["code"],
        "grant_types_supported": ["authorization_code", "refresh_token"],
        "token_endpoint_auth_methods_supported": ["none", "client_secret_post", "client_secret_basic"],
        "code_challenge_methods_supported": ["S256"],
        "scopes_supported": ["read", "write"],
    }


@router.post("/oauth/register", status_code=201)
def register_client(body: RegisterClientInput, db=Depends(_db_session)):
    if body.token_endpoint_auth_method not in {"none", "client_secret_post", "client_secret_basic"}:
        return _oauth_error(400, "invalid_client_metadata", "Unsupported token_endpoint_auth_method")
    if any(not _valid_redirect_uri(u) for u in body.redirect_uris):
        return _oauth_error(400, "invalid_redirect_uri", "All redirect_uris must be https:// or http://localhost|127.0.0.1")
    client_id = f"mcp_{secrets.token_urlsafe(16)}"
    secret = None
    secret_hash = None
    if body.token_endpoint_auth_method != "none":
        secret = secrets.token_urlsafe(32)
        secret_hash = digest(secret)
    row = OAuthClient(
        client_id=client_id,
        client_secret_hash=secret_hash,
        client_name=body.client_name.strip()[:200] or "MCP Client",
        redirect_uris=body.redirect_uris,
        token_endpoint_auth_method=body.token_endpoint_auth_method,
    )
    db.add(row)
    db.flush()
    db.add(Audit(actor="oauth:register", action="oauth.register", entity_id=row.id,
                 snapshot={"client_id": client_id, "client_name": row.client_name, "redirect_uris": row.redirect_uris}))
    resp = {
        "client_id": client_id,
        "client_name": row.client_name,
        "redirect_uris": row.redirect_uris,
        "token_endpoint_auth_method": row.token_endpoint_auth_method,
        "grant_types": ["authorization_code", "refresh_token"],
        "response_types": ["code"],
    }
    if secret is not None:
        resp["client_secret"] = secret
    return JSONResponse(resp, status_code=201, headers={"Cache-Control": "no-store"})


@router.get("/oauth/authorize")
def authorize_page():
    return FileResponse(STATIC / "authorize.html", headers={"Cache-Control": "no-store"})


@router.get("/oauth/context")
def authorize_context(
    response_type: str = "code",
    client_id: str = "",
    redirect_uri: str = "",
    code_challenge: str = "",
    code_challenge_method: str = "S256",
    scope: str = "write",
    state: str = "",
    resource: str | None = None,
    db=Depends(_db_session),
):
    client, normalized_scope = _validate_authorize_params(
        db,
        response_type=response_type,
        client_id=client_id,
        redirect_uri=redirect_uri,
        code_challenge=code_challenge,
        code_challenge_method=code_challenge_method,
        scope=scope,
        resource=resource,
    )
    try:
        p = principal()
        auth_info = {"authenticated": p.kind == "session", "email": p.email, "csrf": p.credential_id} if p.kind == "session" else {"authenticated": False}
    except HTTPException:
        auth_info = {"authenticated": False}
    return {
        **auth_info,
        "client_id": client.client_id,
        "client_name": client.client_name,
        "redirect_uri": redirect_uri,
        "redirect_origin": urlsplit(redirect_uri).netloc or redirect_uri,
        "scope": normalized_scope,
        "state": state,
    }


@router.post("/oauth/authorize")
def authorize_submit(body: AuthorizeDecisionInput, db=Depends(_db_session)):
    p = require_human()
    client, normalized_scope = _validate_authorize_params(
        db,
        response_type="code",
        client_id=body.client_id,
        redirect_uri=body.redirect_uri,
        code_challenge=body.code_challenge,
        code_challenge_method=body.code_challenge_method,
        scope=body.scope,
        resource=body.resource,
    )
    if body.decision == "deny":
        return {"redirect_to": _append_query(body.redirect_uri, {"error": "access_denied", "state": body.state})}

    raw_code = secrets.token_urlsafe(32)
    code_row = OAuthCode(
        code_hash=digest(raw_code),
        client_id=client.client_id,
        owner=p.email,
        scope=normalized_scope,
        redirect_uri=body.redirect_uri,
        code_challenge=body.code_challenge,
        code_challenge_method="S256",
        expires_at=now() + timedelta(minutes=5),
    )
    db.add(code_row)
    db.flush()
    db.add(Audit(actor=p.actor, action="oauth.authorize", entity_id=code_row.id,
                 snapshot={"client_id": client.client_id, "client_name": client.client_name, "scope": normalized_scope}))
    return {"redirect_to": _append_query(body.redirect_uri, {"code": raw_code, "state": body.state})}


async def _read_token_params(request: Request) -> dict[str, str]:
    ctype = (request.headers.get("content-type") or "").lower()
    if "application/json" in ctype:
        data = await request.json()
        return {str(k): str(v) for k, v in (data or {}).items() if v is not None}
    form = await request.form()
    return {str(k): str(v) for k, v in form.items()}


def _extract_client_auth(request: Request, params: dict[str, str]) -> tuple[str, str | None]:
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("basic "):
        try:
            decoded = base64.b64decode(auth[6:].strip()).decode("utf-8")
            cid, csec = decoded.split(":", 1)
            return cid, csec
        except Exception:
            return "", None
    return params.get("client_id", ""), params.get("client_secret")


def _verify_pkce_s256(verifier: str, challenge: str) -> bool:
    if not verifier or not (43 <= len(verifier) <= 128):
        return False
    computed = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).rstrip(b"=").decode("ascii")
    return secrets.compare_digest(computed, challenge)


@router.post("/api/v1/oauth/pairing-codes", status_code=201)
def create_pairing_code(body: PairingCodeInput, db=Depends(_db_session)):
    """Issue a short-lived (5 min) single-use authorization code for agents that cannot run an OAuth browser callback."""
    p = require_human()
    clean_name = body.name.strip()[:100] or "Agent"
    client_id = f"pair_{secrets.token_urlsafe(12)}"
    client = OAuthClient(
        client_id=client_id,
        client_secret_hash=None,
        client_name=clean_name,
        redirect_uris=["urn:feedmob:pairing"],
        token_endpoint_auth_method="none",
    )
    db.add(client)
    raw_code = _generate_pairing_code()
    expires_at = now() + timedelta(minutes=5)
    code_row = OAuthCode(
        code_hash=digest(raw_code),
        client_id=client_id,
        owner=p.email,
        scope=body.scope,
        redirect_uri="urn:feedmob:pairing",
        code_challenge=clean_name,
        code_challenge_method="pairing",
        expires_at=expires_at,
    )
    db.add(code_row)
    db.flush()
    db.add(Audit(
        actor=p.actor,
        action="oauth.pairing_create",
        entity_id=code_row.id,
        snapshot={"client_id": client_id, "client_name": clean_name, "scope": body.scope, "expires_at": expires_at.isoformat()},
    ))
    return JSONResponse({
        "code": raw_code,
        "client_name": clean_name,
        "scope": body.scope,
        "expires_in": 300,
        "expires_at": expires_at.isoformat(),
        "exchange_url": f"{_base_url()}/oauth/exchange-code",
    }, status_code=201, headers={"Cache-Control": "no-store"})


@router.post("/oauth/exchange-code")
def exchange_pairing_code_endpoint(body: PairingExchangeInput, db=Depends(_db_session)):
    """Exchange a one-time authorization code (FM-XXXX-XXXX-XXXX) for an OAuth Bearer access_token and refresh_token."""
    return _exchange_pairing_code(db, body.code, body.client_name)


@router.post("/oauth/token")
async def token_exchange(request: Request, db=Depends(_db_session)):
    params = await _read_token_params(request)
    grant_type = params.get("grant_type", "")
    if grant_type == "pairing_code":
        return _exchange_pairing_code(db, params.get("code", ""), params.get("client_name"))
    client_id, client_secret = _extract_client_auth(request, params)
    client = db.scalar(select(OAuthClient).where(OAuthClient.client_id == client_id))
    if client is None:
        return _oauth_error(401, "invalid_client", "Unknown client_id")
    if client.client_secret_hash is not None:
        if not client_secret or not secrets.compare_digest(digest(client_secret), client.client_secret_hash):
            return _oauth_error(401, "invalid_client", "Invalid client_secret")

    cred_name = f"oauth:{client.client_name}"[:100]

    if grant_type == "authorization_code":
        raw_code = params.get("code", "")
        redirect_uri = params.get("redirect_uri", "")
        code_verifier = params.get("code_verifier", "")
        code_row = db.scalar(select(OAuthCode).where(OAuthCode.code_hash == digest(raw_code)).with_for_update())
        if (
            code_row is None
            or code_row.used_at is not None
            or code_row.expires_at <= now()
            or code_row.client_id != client.client_id
            or code_row.redirect_uri != redirect_uri
        ):
            return _oauth_error(400, "invalid_grant", "Authorization code is invalid, expired, or already used")
        code_row.used_at = now()
        if not _verify_pkce_s256(code_verifier, code_row.code_challenge):
            return _oauth_error(400, "invalid_grant", "PKCE verification failed")
        access_row, access_token = issue(db, code_row.owner, cred_name, kind="oauth", scope=code_row.scope, hours=12)
        refresh_row, refresh_token = issue(db, code_row.owner, cred_name, kind="oauth_refresh", scope=code_row.scope, hours=24 * 30)
        db.add(Audit(actor=f"{code_row.owner}:oauth:{client.client_name}", action="oauth.token",
                     entity_id=access_row.id, snapshot={"client_id": client.client_id, "scope": code_row.scope, "refresh_id": refresh_row.id}))
        return JSONResponse({
            "access_token": access_token,
            "token_type": "Bearer",
            "expires_in": 12 * 3600,
            "refresh_token": refresh_token,
            "scope": code_row.scope,
        }, headers={"Cache-Control": "no-store"})

    if grant_type == "refresh_token":
        raw_refresh = params.get("refresh_token", "")
        refresh_row = db.scalar(select(Credential).where(
            Credential.token_hash == digest(raw_refresh),
            Credential.kind == "oauth_refresh",
            Credential.revoked.is_(False),
        ).with_for_update())
        if refresh_row is None or (refresh_row.expires_at is not None and refresh_row.expires_at <= now()) or refresh_row.name != cred_name:
            return _oauth_error(400, "invalid_grant", "Refresh token is invalid or expired")
        refresh_row.revoked = True
        access_row, access_token = issue(db, refresh_row.owner, cred_name, kind="oauth", scope=refresh_row.scope, hours=12)
        new_refresh_row, new_refresh_token = issue(db, refresh_row.owner, cred_name, kind="oauth_refresh", scope=refresh_row.scope, hours=24 * 30)
        db.add(Audit(actor=f"{refresh_row.owner}:oauth:{client.client_name}", action="oauth.refresh",
                     entity_id=access_row.id, snapshot={"client_id": client.client_id, "scope": refresh_row.scope, "refresh_id": new_refresh_row.id}))
        return JSONResponse({
            "access_token": access_token,
            "token_type": "Bearer",
            "expires_in": 12 * 3600,
            "refresh_token": new_refresh_token,
            "scope": refresh_row.scope,
        }, headers={"Cache-Control": "no-store"})

    return _oauth_error(400, "unsupported_grant_type", "Only authorization_code and refresh_token are supported")


@router.post("/oauth/revoke")
async def revoke_token(request: Request, db=Depends(_db_session)):
    params = await _read_token_params(request)
    raw = params.get("token", "")
    if raw:
        row = db.scalar(select(Credential).where(
            Credential.token_hash == digest(raw),
            Credential.kind.in_(("oauth", "oauth_refresh")),
        ))
        if row is not None and not row.revoked:
            row.revoked = True
            db.add(Audit(actor="oauth:revoke", action="oauth.revoke", entity_id=row.id, snapshot={"name": row.name, "kind": row.kind}))
    return JSONResponse({}, headers={"Cache-Control": "no-store"})
