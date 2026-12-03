"""Client HTTP per l'API locale del gateway (/api/info, /api/status)."""
from __future__ import annotations

import asyncio
from typing import Any

import aiohttp

from .const import REQUEST_TIMEOUT


class RaptorApiError(Exception):
    """Dispositivo non raggiungibile o risposta non valida."""


async def _get_json(session: aiohttp.ClientSession, host: str, path: str) -> dict[str, Any]:
    url = f"http://{host}{path}"
    try:
        async with asyncio.timeout(REQUEST_TIMEOUT):
            async with session.get(url) as resp:
                resp.raise_for_status()
                data = await resp.json(content_type=None)
    except (aiohttp.ClientError, TimeoutError, ValueError) as err:
        raise RaptorApiError(f"{url}: {err}") from err

    if not isinstance(data, dict):
        raise RaptorApiError(f"{url}: risposta inattesa")
    return data


async def async_get_info(session: aiohttp.ClientSession, host: str) -> dict[str, Any]:
    return await _get_json(session, host, "/api/info")


async def async_get_status(session: aiohttp.ClientSession, host: str) -> dict[str, Any]:
    return await _get_json(session, host, "/api/status")


async def async_get_entities(session: aiohttp.ClientSession, host: str) -> dict[str, Any]:
    """Elenco delle entita' del firmware (stesse della discovery MQTT)."""
    return await _get_json(session, host, "/api/entities")
