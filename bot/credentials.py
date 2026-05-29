"""Validate .env credentials and obtain REST API tokens when possible."""

from __future__ import annotations

import logging
from dataclasses import replace
from typing import TYPE_CHECKING

import httpx

from bot.paths import python_cmd

if TYPE_CHECKING:
    from bot.config import Settings

logger = logging.getLogger(__name__)

ENV_PLACEHOLDERS = frozenset(
    {
        "your_api_token_here",
        "your_bot_password",
        "changeme",
        "password",
        "token",
        "secret",
    }
)


class CredentialsError(ValueError):
    """Missing or invalid TrueConf credentials in .env."""


def is_placeholder(value: str) -> bool:
    v = (value or "").strip()
    return not v or v.lower() in ENV_PLACEHOLDERS or v.startswith("your_")


def validate_credentials(settings: Settings) -> None:
    """Fail fast with a clear message before bot/web start."""
    missing: list[str] = []
    if is_placeholder(settings.bot_password):
        missing.append("TRUECONF_BOT_PASSWORD (пароль учётки бота на TrueConf Server)")
    if not settings.bot_login:
        missing.append("TRUECONF_BOT_LOGIN")
    if not settings.admin_login:
        missing.append("TRUECONF_ADMIN_LOGIN")
    if is_placeholder(settings.api_token):
        has_oauth = bool(settings.oauth_client_id and settings.oauth_client_secret)
        if not has_oauth:
            missing.append(
                "TRUECONF_API_TOKEN (токен из API → OAuth2 или Веб → Безопасность) "
                "ИЛИ TRUECONF_OAUTH_CLIENT_ID + TRUECONF_OAUTH_CLIENT_SECRET"
            )
    if missing:
        raise CredentialsError(
            "В .env не заданы реальные учётные данные (сейчас стоят примеры из .env.example):\n  • "
            + "\n  • ".join(missing)
            + f"\n\nЗапустите: {python_cmd('scripts/setup_env.py')}"
        )


def check_bot_password(settings: Settings) -> None:
    """Verify Chatbot Connector login against the server."""
    scheme = "https" if settings.https else "http"
    host = settings.server.removeprefix("https://").removeprefix("http://").rstrip("/")
    url = f"{scheme}://{host}/bridge/api/client/v1/oauth/token"
    payload = {
        "client_id": "chat_bot",
        "grant_type": "password",
        "username": settings.bot_login,
        "password": settings.bot_password,
    }
    with httpx.Client(verify=settings.verify_ssl, timeout=15.0) as client:
        response = client.post(url, json=payload)
    if response.status_code == 401:
        raise CredentialsError(
            f"Сервер отклонил логин/пароль бота ({settings.bot_login}). "
            "Проверьте TRUECONF_BOT_PASSWORD и что у учётки включён Chatbot Connector."
        )
    if response.status_code >= 400:
        raise CredentialsError(
            f"Ошибка авторизации бота: HTTP {response.status_code} {response.text[:200]}"
        )


def fetch_rest_api_token(settings: Settings) -> str:
    """Obtain Bearer token for /api/v4 via OAuth2."""
    scheme = "https" if settings.https else "http"
    host = settings.server.removeprefix("https://").removeprefix("http://").rstrip("/")
    url = f"{scheme}://{host}/oauth2/v1/token"

    if settings.oauth_client_id and settings.oauth_client_secret:
        if not is_placeholder(settings.bot_password):
            body = {
                "grant_type": "password",
                "username": settings.bot_login,
                "password": settings.bot_password,
                "client_id": settings.oauth_client_id,
                "client_secret": settings.oauth_client_secret,
            }
        else:
            body = {
                "grant_type": "client_credentials",
                "client_id": settings.oauth_client_id,
                "client_secret": settings.oauth_client_secret,
            }
    else:
        raise CredentialsError("Нет OAuth client_id/secret для автоматического получения API-токена")

    with httpx.Client(verify=settings.verify_ssl, timeout=15.0) as client:
        response = client.post(url, data=body)
    if response.status_code >= 400:
        raise CredentialsError(
            f"Не удалось получить REST API токен: HTTP {response.status_code} {response.text[:300]}"
        )
    token = response.json().get("access_token")
    if not token:
        raise CredentialsError("OAuth2 ответ не содержит access_token")
    logger.info("REST API token obtained via OAuth2 (%s)", body["grant_type"])
    return str(token)


def resolve_api_token(settings: Settings) -> Settings:
    """Return settings with a valid api_token (explicit or via OAuth2)."""
    if settings.api_token and not is_placeholder(settings.api_token):
        return settings
    token = fetch_rest_api_token(settings)
    return replace(settings, api_token=token)


def prepare_settings(settings: Settings, *, verify_bot: bool = True) -> Settings:
    validate_credentials(settings)
    if verify_bot:
        check_bot_password(settings)
    return resolve_api_token(settings)
