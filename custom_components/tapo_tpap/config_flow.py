"""UI setup: the plug's IP address plus the TP-Link account the plug is paired with."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers.device_registry import format_mac
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .api import TapoAuthError, async_probe
from .const import CONF_MODEL, DOMAIN

_LOGGER = logging.getLogger(__name__)

PASSWORD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
EMAIL = TextSelector(TextSelectorConfig(type=TextSelectorType.EMAIL))
USER_SCHEMA = vol.Schema(
    {vol.Required(CONF_HOST): str, vol.Required(CONF_USERNAME): EMAIL, vol.Required(CONF_PASSWORD): PASSWORD}
)
AUTH_SCHEMA = vol.Schema({vol.Required(CONF_USERNAME): EMAIL, vol.Required(CONF_PASSWORD): PASSWORD})
HOST_SCHEMA = vol.Schema({vol.Required(CONF_HOST): str})


async def _try(host: str, username: str, password: str, errors: dict[str, str]) -> dict[str, Any] | None:
    try:
        return await async_probe(host, username, password)
    except TapoAuthError:
        errors["base"] = "invalid_auth"
    except Exception:  # timeouts, refused connections, wrong address
        _LOGGER.debug("Could not reach the plug at %s", host, exc_info=True)
        errors["base"] = "cannot_connect"
    return None


class TapoTpapConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            info = await _try(host, user_input[CONF_USERNAME], user_input[CONF_PASSWORD], errors)
            if info:
                await self.async_set_unique_id(format_mac(info["mac"]))
                self._abort_if_unique_id_configured(updates={CONF_HOST: host})
                return self.async_create_entry(
                    title=info.get("nickname") or info.get("model") or host,
                    data={**user_input, CONF_HOST: host, CONF_MODEL: info.get("model")},
                )
        return self.async_show_form(
            step_id="user", data_schema=self.add_suggested_values_to_schema(USER_SCHEMA, user_input), errors=errors
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Changing the TP-Link account password logs every plug out; this takes the new one."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            if await _try(entry.data[CONF_HOST], user_input[CONF_USERNAME], user_input[CONF_PASSWORD], errors):
                return self.async_update_reload_and_abort(entry, data_updates=user_input)
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=self.add_suggested_values_to_schema(
                AUTH_SCHEMA, user_input or {CONF_USERNAME: entry.data[CONF_USERNAME]}
            ),
            errors=errors,
            description_placeholders={"name": entry.title},
        )

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The plug got a new IP address."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            info = await _try(host, entry.data[CONF_USERNAME], entry.data[CONF_PASSWORD], errors)
            if info:
                await self.async_set_unique_id(format_mac(info["mac"]))
                self._abort_if_unique_id_mismatch(reason="wrong_device")
                return self.async_update_reload_and_abort(entry, data_updates={CONF_HOST: host})
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(HOST_SCHEMA, user_input or {CONF_HOST: entry.data[CONF_HOST]}),
            errors=errors,
        )
