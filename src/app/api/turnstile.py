"""Cloudflare Turnstile human-verification endpoints."""

from __future__ import annotations

import json
from typing import Any
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Request

from app.auth import get_current_user_email
from app.config import AppConfig, AppError, get_config
from app.schemas import TurnstileConfigOut, TurnstileVerifyRequest, TurnstileVerifyResponse

SITEVERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"

router = APIRouter(
    prefix="/api/turnstile",
    tags=["turnstile"],
    dependencies=[Depends(get_current_user_email)],
)


async def _verify_turnstile_token(
    secret: str, token: str, remote_ip: str | None = None
) -> dict[str, Any]:
    form_data: dict[str, str] = {"secret": secret, "response": token}
    if remote_ip:
        form_data["remoteip"] = remote_ip
    encoded_body = urlencode(form_data)

    try:
        from js import Object, fetch as js_fetch  # type: ignore[import-not-found]
        from pyodide.ffi import to_js  # type: ignore[import-not-found]

        init = to_js(
            {
                "method": "POST",
                "headers": {"Content-Type": "application/x-www-form-urlencoded"},
                "body": encoded_body,
            },
            dict_converter=Object.fromEntries,
        )
        resp = await js_fetch(SITEVERIFY_URL, init)
        if not resp.ok:
            raise AppError(502, "turnstile_unavailable", "Unable to reach Turnstile verification service.")
        return json.loads(await resp.text())
    except ImportError:
        import urllib.request

        req = urllib.request.Request(
            SITEVERIFY_URL,
            data=encoded_body.encode("utf-8"),
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:  # noqa: S310
            return json.loads(resp.read().decode("utf-8"))


@router.get("/config", response_model=TurnstileConfigOut)
async def get_turnstile_config(
    config: AppConfig = Depends(get_config),
) -> TurnstileConfigOut:
    enabled = bool(config.turnstile_site_key and config.turnstile_secret_key)
    return TurnstileConfigOut(
        enabled=enabled,
        site_key=config.turnstile_site_key if enabled else None,
    )


@router.post("/verify", response_model=TurnstileVerifyResponse)
async def verify_turnstile(
    payload: TurnstileVerifyRequest,
    request: Request,
    config: AppConfig = Depends(get_config),
) -> TurnstileVerifyResponse:
    if not config.turnstile_site_key or not config.turnstile_secret_key:
        return TurnstileVerifyResponse(verified=True)

    remote_ip = request.headers.get("CF-Connecting-IP")
    result = await _verify_turnstile_token(config.turnstile_secret_key, payload.token, remote_ip)
    if not result.get("success"):
        raise AppError(
            403,
            "turnstile_failed",
            "Human verification failed. Please complete the challenge again.",
        )

    return TurnstileVerifyResponse(verified=True)
