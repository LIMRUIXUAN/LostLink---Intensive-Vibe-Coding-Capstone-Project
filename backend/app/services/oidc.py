"""Minimal OIDC authorization-code boundary with server-side state and PKCE."""

from __future__ import annotations

import base64
import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx
import jwt

from ..db import connect
from ..security import role_from_groups


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _configured() -> tuple[str, str, str, str]:
    issuer = os.getenv("OIDC_ISSUER", "").rstrip("/")
    client_id = os.getenv("OIDC_CLIENT_ID", "")
    client_secret = os.getenv("OIDC_CLIENT_SECRET", "")
    redirect_uri = os.getenv("OIDC_REDIRECT_URI", "")
    if not all((issuer, client_id, client_secret, redirect_uri)):
        raise ValueError("Institutional OIDC is not configured. Set OIDC_ISSUER, OIDC_CLIENT_ID, OIDC_CLIENT_SECRET, and OIDC_REDIRECT_URI.")
    return issuer, client_id, client_secret, redirect_uri


async def _metadata(issuer: str) -> dict:
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(f"{issuer}/.well-known/openid-configuration")
        response.raise_for_status()
        return response.json()


def _verifier() -> str:
    return secrets.token_urlsafe(64)


def _challenge(verifier: str) -> str:
    return base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()


def _validate_id_token(id_token: str, jwks_uri: str, issuer: str, client_id: str, expected_nonce: str) -> dict:
    """Validate all signed identity claims before a LostLink session exists."""
    algorithm = jwt.get_unverified_header(id_token).get("alg")
    if algorithm not in {"RS256", "RS384", "RS512", "ES256", "ES384", "ES512"}:
        raise ValueError("The school identity token uses an unsupported signing algorithm.")
    signing_key = jwt.PyJWKClient(jwks_uri).get_signing_key_from_jwt(id_token).key
    claims = jwt.decode(id_token, signing_key, algorithms=[algorithm], audience=client_id, issuer=issuer)
    if not secrets.compare_digest(str(claims.get("nonce", "")), expected_nonce):
        raise ValueError("The school identity response could not be verified.")
    return claims


async def login_url(return_to: str) -> str:
    issuer, client_id, _, redirect_uri = _configured()
    if not return_to.startswith("/") or return_to.startswith("//"):
        return_to = "/"
    metadata = await _metadata(issuer)
    state, nonce, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(32), _verifier()
    created = datetime.now(timezone.utc).isoformat()
    expires = (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat()
    connection = connect()
    connection.execute(
        "INSERT INTO oidc_transactions (state_hash, code_verifier, nonce, redirect_after, expires_at, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (_hash(state), verifier, nonce, return_to, expires, created),
    )
    connection.commit()
    connection.close()
    params = {
        "client_id": client_id, "response_type": "code", "scope": "openid profile email",
        "redirect_uri": redirect_uri, "state": state, "nonce": nonce,
        "code_challenge": _challenge(verifier), "code_challenge_method": "S256",
    }
    return f"{metadata['authorization_endpoint']}?{urlencode(params)}"


async def complete_login(code: str, state: str) -> tuple[dict, str]:
    issuer, client_id, client_secret, redirect_uri = _configured()
    connection = connect()
    transaction = connection.execute("SELECT * FROM oidc_transactions WHERE state_hash = ?", (_hash(state),)).fetchone()
    connection.execute("DELETE FROM oidc_transactions WHERE state_hash = ?", (_hash(state),))
    connection.commit()
    connection.close()
    if not transaction or datetime.fromisoformat(transaction["expires_at"]) <= datetime.now(timezone.utc):
        raise ValueError("The sign-in request expired. Start again from LostLink.")
    metadata = await _metadata(issuer)
    async with httpx.AsyncClient(timeout=10) as client:
        token_response = await client.post(
            metadata["token_endpoint"],
            data={"grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri, "client_id": client_id, "client_secret": client_secret, "code_verifier": transaction["code_verifier"]},
            headers={"Accept": "application/json"},
        )
        token_response.raise_for_status()
    token = token_response.json()
    id_token = token.get("id_token")
    if not isinstance(id_token, str):
        raise ValueError("The school identity provider did not return an ID token.")
    claims = _validate_id_token(id_token, metadata["jwks_uri"], issuer, client_id, transaction["nonce"])
    subject = str(claims.get("sub", "")).strip()
    if not subject:
        raise ValueError("The school identity response did not contain a subject.")
    email = str(claims.get("email") or "").strip()
    allowed_domain = os.getenv("OIDC_ALLOWED_EMAIL_DOMAIN", "").casefold().lstrip("@")
    if allowed_domain and (not email or email.casefold().split("@")[-1] != allowed_domain):
        raise ValueError("The school identity account is not in the approved campus domain.")
    group_claim = os.getenv("OIDC_GROUPS_CLAIM", "groups")
    profile = {
        "id": f"oidc:{issuer}:{subject}",
        "name": str(claims.get("name") or claims.get("preferred_username") or "Campus member"),
        "email": email,
        "role": role_from_groups(claims.get(group_claim)),
    }
    return profile, transaction["redirect_after"]
