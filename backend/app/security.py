"""Institutional-session authorization.

`X-User-*` headers are intentionally never read.  Tests can opt into a
separate, explicit test-only principal while production only accepts opaque
server-side sessions created after OIDC validation.
"""

from __future__ import annotations

import hashlib
import os
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request

from .db import connect
from .models.states import Role


SESSION_COOKIE = "lostlink_session"
TEST_PRINCIPAL_HEADER = "X-LostLink-Test-Principal"


@dataclass(frozen=True)
class Actor:
    id: str
    role: Role


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _test_actor(request: Request) -> Actor | None:
    if os.getenv("LOSTLINK_AUTH_MODE", "").casefold() != "test":
        return None
    raw = request.headers.get(TEST_PRINCIPAL_HEADER)
    if not raw or ":" not in raw:
        return None
    user_id, role = raw.rsplit(":", 1)
    try:
        parsed = Role(role)
    except ValueError as error:
        raise HTTPException(status_code=403, detail="Unsupported test role.") from error
    # Finder/owner only exist as report relationships in the real application.
    return Actor(user_id, Role.MEMBER if parsed in {Role.FINDER, Role.OWNER} else parsed)


def get_actor(request: Request) -> Actor:
    test_actor = _test_actor(request)
    if test_actor:
        return test_actor
    session_id = request.cookies.get(SESSION_COOKIE)
    if not session_id:
        raise HTTPException(status_code=401, detail="Sign in with your school account to continue.")
    connection = connect()
    row = connection.execute("SELECT * FROM auth_sessions WHERE id_hash = ?", (_hash(session_id),)).fetchone()
    if not row or datetime.fromisoformat(row["expires_at"]) <= datetime.now(timezone.utc):
        if row:
            connection.execute("DELETE FROM auth_sessions WHERE id_hash = ?", (_hash(session_id),))
        connection.close()
        raise HTTPException(status_code=401, detail="Your LostLink session has expired. Sign in again.")
    connection.close()
    try:
        return Actor(row["user_id"], Role(row["role"]))
    except ValueError as error:  # A corrupted session cannot become privileged.
        raise HTTPException(status_code=401, detail="Your LostLink session is invalid.") from error


def _csrf_valid(request: Request, actor: Actor) -> bool:
    if _test_actor(request):
        return True
    session_id = request.cookies.get(SESSION_COOKIE)
    provided = request.headers.get("X-CSRF-Token", "")
    if not session_id or not provided:
        return False
    connection = connect()
    row = connection.execute("SELECT csrf_token FROM auth_sessions WHERE id_hash = ? AND user_id = ?", (_hash(session_id), actor.id)).fetchone()
    connection.close()
    return bool(row and secrets.compare_digest(provided, row["csrf_token"]))


def require_roles(*allowed: Role, csrf: bool = False):
    def dependency(request: Request, actor: Actor = Depends(get_actor)) -> Actor:
        if actor.role not in allowed:
            raise HTTPException(status_code=403, detail="This action is not available for your role.")
        if csrf and not _csrf_valid(request, actor):
            raise HTTPException(status_code=403, detail="A valid CSRF token is required for this action.")
        return actor

    return dependency


def member_actor(actor: Actor = Depends(get_actor)) -> Actor:
    if actor.role not in {Role.MEMBER, Role.STAFF, Role.ADMIN}:
        raise HTTPException(status_code=403, detail="Campus-member authorization required.")
    return actor


def staff_actor(actor: Actor = Depends(get_actor)) -> Actor:
    if actor.role not in {Role.STAFF, Role.ADMIN}:
        raise HTTPException(status_code=403, detail="Staff authorization required.")
    return actor


def admin_actor(actor: Actor = Depends(get_actor)) -> Actor:
    if actor.role != Role.ADMIN:
        raise HTTPException(status_code=403, detail="Administrator authorization required.")
    return actor


def create_session(user_id: str, role: Role, name: str, email: str) -> tuple[str, str, str]:
    raw_session = secrets.token_urlsafe(32)
    csrf_token = secrets.token_urlsafe(32)
    created = now_iso()
    expires = (datetime.now(timezone.utc) + timedelta(hours=8)).isoformat()
    connection = connect()
    connection.execute(
        "INSERT INTO users (id, role, name, email, created_at) VALUES (?, ?, ?, ?, ?) ON CONFLICT(id) DO UPDATE SET role = excluded.role, name = excluded.name, email = excluded.email",
        (user_id, role.value, name[:160] or "Campus member", email[:320], created),
    )
    connection.execute(
        "INSERT INTO auth_sessions (id_hash, user_id, role, csrf_token, expires_at, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (_hash(raw_session), user_id, role.value, csrf_token, expires, created),
    )
    connection.commit()
    connection.close()
    return raw_session, csrf_token, expires


def revoke_session(request: Request) -> None:
    session_id = request.cookies.get(SESSION_COOKIE)
    if not session_id:
        return
    connection = connect()
    connection.execute("DELETE FROM auth_sessions WHERE id_hash = ?", (_hash(session_id),))
    connection.commit()
    connection.close()


def session_profile(actor: Actor, request: Request) -> dict[str, str]:
    if _test_actor(request):
        return {"id": actor.id, "role": actor.role.value, "csrf_token": "test-csrf", "expires_at": "test"}
    session_id = request.cookies.get(SESSION_COOKIE)
    connection = connect()
    row = connection.execute("SELECT csrf_token, expires_at FROM auth_sessions WHERE id_hash = ? AND user_id = ?", (_hash(session_id or ""), actor.id)).fetchone()
    connection.close()
    if not row:
        raise HTTPException(status_code=401, detail="Your LostLink session is invalid.")
    return {"id": actor.id, "role": actor.role.value, "csrf_token": row["csrf_token"], "expires_at": row["expires_at"]}


def role_from_groups(groups: object) -> Role:
    if isinstance(groups, str):
        group_values = {entry.strip() for entry in groups.split(",") if entry.strip()}
    elif isinstance(groups, list):
        group_values = {str(entry) for entry in groups}
    else:
        group_values = set()
    admin_groups = {entry.strip() for entry in os.getenv("LOSTLINK_ADMIN_GROUP_IDS", "").split(",") if entry.strip()}
    staff_groups = {entry.strip() for entry in os.getenv("LOSTLINK_STAFF_GROUP_IDS", "").split(",") if entry.strip()}
    if admin_groups & group_values:
        return Role.ADMIN
    if staff_groups & group_values:
        return Role.STAFF
    return Role.MEMBER
