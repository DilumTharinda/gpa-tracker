"""Application configuration, Worker env access, and structured API error type."""

from __future__ import annotations

from dataclasses import dataclass
import os
from typing import Any

from fastapi import Request


class AppError(Exception):
    """Structured application error rendered as {error: {code, message}}."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


@dataclass(frozen=True, slots=True)
class AppConfig:
    environment: str
    dev_bypass_auth: bool
    access_team_domain: str
    access_aud: str
    allowed_email: str
    turnstile_site_key: str = ""
    turnstile_secret_key: str = ""


def _env_get(env: Any, key: str, default: str = "") -> str:
    if env is not None:
        val = getattr(env, key, None)
        if val is not None:
            return str(val)
        if isinstance(env, dict) and key in env and env[key] is not None:
            return str(env[key])
    return os.environ.get(key, default)


def get_worker_env(request: Request) -> Any:
    return request.scope.get("env")


async def get_config(request: Request) -> AppConfig:
    env = get_worker_env(request)
    environment = _env_get(env, "ENVIRONMENT", "development").strip().lower()
    dev_bypass = _env_get(env, "DEV_BYPASS_AUTH", "false").strip().lower() in (
        "1",
        "true",
        "yes",
    )
    if environment == "production" and dev_bypass:
        raise RuntimeError("DEV_BYPASS_AUTH must never be enabled in production")

    return AppConfig(
        environment=environment,
        dev_bypass_auth=dev_bypass,
        access_team_domain=_env_get(env, "ACCESS_TEAM_DOMAIN", "").strip(),
        access_aud=_env_get(env, "ACCESS_AUD", "").strip(),
        allowed_email=_env_get(env, "ALLOWED_EMAIL", "").strip().lower(),
        turnstile_site_key=_env_get(env, "TURNSTILE_SITE_KEY", "").strip(),
        turnstile_secret_key=_env_get(env, "TURNSTILE_SECRET_KEY", "").strip(),
    )
