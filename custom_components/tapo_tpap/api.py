"""Thin wrapper around the `tapo` library, which speaks both the older KLAP login and the newer TPAP one."""

from __future__ import annotations

from typing import Any

from tapo import ApiClient

from .const import ENERGY_MODEL_PREFIXES

TIMEOUT_S = 10


class TapoAuthError(Exception):
    """The plug rejected the TP-Link account email or password."""


def is_auth_error(err: Exception) -> bool:
    """True when the plug refused the login itself, not just an expired session.

    The library raises plain exceptions whose text carries the reason, e.g.
    "Unauthorized: HASH_MISMATCH: ..." for a wrong password and "Unauthorized: FORBIDDEN: ..." when the plug turns
    down the login method. An expired session is also "Unauthorized" but fixes itself with a fresh login.
    """
    text = str(err)
    return "Unauthorized" in text and "expired" not in text.lower()


def has_energy(model: str | None) -> bool:
    return bool(model) and model.upper().startswith(ENERGY_MODEL_PREFIXES)


async def async_connect(host: str, username: str, password: str, model: str | None = None) -> Any:
    """Log in and return a device handler. Energy plugs get the handler that can read power."""
    client = ApiClient(username, password, timeout_s=TIMEOUT_S)
    if model and model.upper().startswith("P115"):
        return await client.p115(host)
    if model and model.upper().startswith("P110"):
        return await client.p110(host)
    return await client.p100(host)


async def async_probe(host: str, username: str, password: str) -> dict[str, Any]:
    """Log in once and read the plug's info. Used by setup, re-login and changing the address."""
    try:
        handler = await async_connect(host, username, password)
        return (await handler.get_device_info()).to_dict()
    except Exception as err:
        if is_auth_error(err):
            raise TapoAuthError(str(err)) from err
        raise
