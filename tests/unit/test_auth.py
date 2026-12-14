"""Unit tests for Cloudflare Access JWT verification (fail-closed & JWKS rotation)."""

from __future__ import annotations

import base64
import json
import time

import anyio
import pytest

from app import auth
from app.config import AppConfig, AppError


def _b64url(data: dict) -> str:
    raw = json.dumps(data, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _make_jwt(header: dict, payload: dict, sig: bytes = b"sig") -> str:
    sig_b64 = base64.urlsafe_b64encode(sig).rstrip(b"=").decode("ascii")
    return f"{_b64url(header)}.{_b64url(payload)}.{sig_b64}"


def _valid_config() -> AppConfig:
    return AppConfig(
        environment="production",
        dev_bypass_auth=False,
        access_team_domain="dilum.cloudflareaccess.com",
        access_aud="aud-tag-123",
        allowed_email="owner@example.com",
    )


def _valid_payload(**overrides) -> dict:
    base = {
        "iss": "https://dilum.cloudflareaccess.com",
        "aud": ["aud-tag-123"],
        "exp": int(time.time()) + 300,
        "email": "owner@example.com",
    }
    base.update(overrides)
    return base


def test_fail_closed_when_config_missing():
    token = _make_jwt({"alg": "RS256", "kid": "k1"}, _valid_payload())
    for bad_cfg in [
        AppConfig("production", False, "", "aud", "owner@example.com"),
        AppConfig("production", False, "team.cloudflareaccess.com", "", "owner@example.com"),
        AppConfig("production", False, "team.cloudflareaccess.com", "aud", ""),
    ]:
        with pytest.raises(AppError) as exc:
            anyio.run(auth.verify_access_jwt, token, bad_cfg)
        assert exc.value.status_code == 401


def test_rejects_expired_wrong_iss_aud_and_email(monkeypatch):
    async def fake_jwks(_domain: str, *, force_refresh: bool = False):
        return [{"kid": "k1", "kty": "RSA"}]

    async def fake_verify(_jwk, _data, _sig):
        return True

    monkeypatch.setattr(auth, "_fetch_jwks", fake_jwks)
    monkeypatch.setattr(auth, "_verify_rs256_webcrypto", fake_verify)
    cfg = _valid_config()

    cases = [
        _make_jwt({"alg": "HS256", "kid": "k1"}, _valid_payload()),
        _make_jwt({"alg": "RS256", "kid": "k1"}, _valid_payload(exp=int(time.time()) - 10)),
        _make_jwt({"alg": "RS256", "kid": "k1"}, _valid_payload(iss="https://evil.cloudflareaccess.com")),
        _make_jwt({"alg": "RS256", "kid": "k1"}, _valid_payload(aud=["wrong-aud"])),
        _make_jwt({"alg": "RS256", "kid": "k1"}, _valid_payload(email="other@example.com")),
    ]
    for tok in cases:
        with pytest.raises(AppError) as exc:
            anyio.run(auth.verify_access_jwt, tok, cfg)
        assert exc.value.status_code == 401


def test_valid_jwt_and_jwks_key_rotation(monkeypatch):
    calls: list[bool] = []

    async def fake_jwks(_domain: str, *, force_refresh: bool = False):
        calls.append(force_refresh)
        if not force_refresh:
            return [{"kid": "old-key", "kty": "RSA"}]
        return [{"kid": "new-key", "kty": "RSA"}]

    async def fake_verify(jwk, _data, _sig):
        return jwk["kid"] == "new-key"

    monkeypatch.setattr(auth, "_fetch_jwks", fake_jwks)
    monkeypatch.setattr(auth, "_verify_rs256_webcrypto", fake_verify)

    token = _make_jwt({"alg": "RS256", "kid": "new-key"}, _valid_payload())
    email = anyio.run(auth.verify_access_jwt, token, _valid_config())
    assert email == "owner@example.com"
    assert calls == [False, True]
