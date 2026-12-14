"""Cloudflare Access JWT verification dependency (doc 02 §4)."""

from __future__ import annotations

import base64
import json
import time
from typing import Any

from fastapi import Depends, Request

from app.config import AppConfig, AppError, get_config

_JWKS_CACHE: dict[str, tuple[float, list[dict[str, Any]]]] = {}
_JWKS_TTL_SECONDS = 300.0


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment + padding)


async def _fetch_jwks(team_domain: str, *, force_refresh: bool = False) -> list[dict[str, Any]]:
    now = time.time()
    if not force_refresh:
        cached = _JWKS_CACHE.get(team_domain)
        if cached and cached[0] > now:
            return cached[1]

    url = f"https://{team_domain}/cdn-cgi/access/certs"
    # Cloudflare Python Workers runtime exposes js.fetch; fall back to urllib in standard Python.
    try:
        from js import fetch as js_fetch  # type: ignore[import-not-found]

        resp = await js_fetch(url)
        if not resp.ok:
            raise AppError(401, "unauthorized", "Unable to fetch Access public keys.")
        raw_text = await resp.text()
        data = json.loads(raw_text)
    except ImportError:
        import urllib.request

        with urllib.request.urlopen(url, timeout=5) as resp:  # noqa: S310
            data = json.loads(resp.read().decode("utf-8"))

    keys = data.get("keys", [])
    if not isinstance(keys, list) or not keys:
        raise AppError(401, "unauthorized", "No public keys returned by Cloudflare Access.")
    _JWKS_CACHE[team_domain] = (now + _JWKS_TTL_SECONDS, keys)
    return keys


async def _verify_rs256_webcrypto(
    jwk: dict[str, Any], signing_input: bytes, signature: bytes
) -> bool:
    """Verify RSASSA-PKCS1-v1_5 SHA-256 signature using Web Crypto in Python Workers."""
    from js import Object, Uint8Array, crypto  # type: ignore[import-not-found]
    from pyodide.ffi import to_js  # type: ignore[import-not-found]

    jwk_js = to_js(jwk, dict_converter=Object.fromEntries)
    algo_js = to_js(
        {"name": "RSASSA-PKCS1-v1_5", "hash": {"name": "SHA-256"}},
        dict_converter=Object.fromEntries,
    )
    usages_js = to_js(["verify"])
    key = await crypto.subtle.importKey("jwk", jwk_js, algo_js, False, usages_js)

    sig_arr = Uint8Array.new(signature)
    data_arr = Uint8Array.new(signing_input)
    return bool(await crypto.subtle.verify("RSASSA-PKCS1-v1_5", key, sig_arr, data_arr))


async def verify_access_jwt(token: str, config: AppConfig) -> str:
    """Verify a Cloudflare Access JWT (fail-closed) and return the authenticated email."""
    if not config.access_team_domain or not config.access_aud or not config.allowed_email:
        raise AppError(
            401,
            "unauthorized",
            "Access authentication is not configured (missing team domain, AUD, or allowed email).",
        )

    parts = token.split(".")
    if len(parts) != 3:
        raise AppError(401, "unauthorized", "Malformed Access token.")

    try:
        header = json.loads(_b64url_decode(parts[0]))
        payload = json.loads(_b64url_decode(parts[1]))
        signature = _b64url_decode(parts[2])
    except Exception as exc:
        raise AppError(401, "unauthorized", "Invalid Access token encoding.") from exc

    if header.get("alg") != "RS256":
        raise AppError(401, "unauthorized", "Unsupported JWT algorithm.")

    now = time.time()
    exp = payload.get("exp")
    if not isinstance(exp, (int, float)) or exp < now:
        raise AppError(401, "unauthorized", "Access token has expired.")

    nbf = payload.get("nbf")
    if isinstance(nbf, (int, float)) and nbf > now + 60:
        raise AppError(401, "unauthorized", "Access token is not yet valid.")

    expected_iss = f"https://{config.access_team_domain}"
    if payload.get("iss") != expected_iss:
        raise AppError(401, "unauthorized", "Access token issuer mismatch.")

    aud = payload.get("aud")
    aud_list = aud if isinstance(aud, list) else [aud]
    if config.access_aud not in aud_list:
        raise AppError(401, "unauthorized", "Access token audience mismatch.")

    keys = await _fetch_jwks(config.access_team_domain)
    kid = header.get("kid")
    matching_keys = [k for k in keys if not kid or k.get("kid") == kid]
    if not matching_keys and kid:
        # Handle Cloudflare Access key rotation by refreshing the JWKS cache once.
        keys = await _fetch_jwks(config.access_team_domain, force_refresh=True)
        matching_keys = [k for k in keys if k.get("kid") == kid]
    if not matching_keys:
        raise AppError(401, "unauthorized", "Signing key not found.")

    signing_input = f"{parts[0]}.{parts[1]}".encode("ascii")
    verified = False
    for jwk in matching_keys:
        try:
            if await _verify_rs256_webcrypto(jwk, signing_input, signature):
                verified = True
                break
        except ImportError as exc:
            raise AppError(
                401,
                "unauthorized",
                "JWT cryptographic verification is only available in the Workers runtime.",
            ) from exc

    if not verified:
        raise AppError(401, "unauthorized", "Access token signature verification failed.")

    email = str(payload.get("email", "")).strip().lower()
    if not email:
        raise AppError(401, "unauthorized", "Access token missing email claim.")
    if email != config.allowed_email:
        raise AppError(401, "unauthorized", "Email is not authorized for this application.")

    return email


async def get_current_user_email(
    request: Request,
    config: AppConfig = Depends(get_config),
) -> str:
    """FastAPI dependency returning the verified owner email."""
    if config.dev_bypass_auth and config.environment != "production":
        return config.allowed_email or "dev@example.com"

    token = request.headers.get("Cf-Access-Jwt-Assertion")
    if not token:
        raise AppError(401, "unauthorized", "Missing Cloudflare Access JWT.")

    return await verify_access_jwt(token, config)
