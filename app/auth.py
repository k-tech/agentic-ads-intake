from contextvars import ContextVar
from dataclasses import dataclass
from datetime import timedelta
import hashlib
import secrets
from fastapi import HTTPException
from sqlalchemy import select
from app.models import Credential, Session, now


@dataclass(frozen=True)
class Principal:
    email: str
    kind: str
    credential_id: str
    name: str = ""
    scope: str = "write"

    @property
    def actor(self):
        return f"{self.email}:{self.kind}:{self.name}"


current: ContextVar[Principal | None] = ContextVar("principal", default=None)


def principal():
    p = current.get()
    if p is None:
        raise HTTPException(401, "请先登录或提供有效凭证")
    return p


def require_write():
    p = principal()
    if p.scope != "write":
        raise HTTPException(403, "此凭证仅可读取")
    return p


def require_human():
    p = require_write()
    if p.kind != "session":
        raise HTTPException(403, "此操作需要管理员本人登录")
    return p


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def issue(db, owner, name, kind="api", scope="write", hours=None):
    token = secrets.token_urlsafe(40)
    row = Credential(owner=owner, name=name, kind=kind, scope=scope, token_hash=digest(token),
                     expires_at=now() + timedelta(hours=hours) if hours else None)
    db.add(row)
    db.flush()
    return row, token


def authenticate(token, kind):
    with Session() as db:
        row = db.scalar(select(Credential).where(Credential.token_hash == digest(token),
                                                 Credential.kind == kind, Credential.revoked.is_(False)))
        if row is None or (row.expires_at is not None and row.expires_at <= now()):
            return None
        return Principal(row.owner, row.kind, row.id, row.name, row.scope)
