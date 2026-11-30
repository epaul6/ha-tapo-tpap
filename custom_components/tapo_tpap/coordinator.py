"""Polls one plug. The switch and the sensors all read from here."""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import async_connect, has_energy, is_auth_error
from .const import CONF_MODEL, DOMAIN, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)

type TapoConfigEntry = ConfigEntry[TapoPlugCoordinator]


@dataclass
class TapoPlugData:
    is_on: bool
    info: dict[str, Any] = field(default_factory=dict)
    power: float | None = None
    today_kwh: float | None = None


class TapoPlugCoordinator(DataUpdateCoordinator[TapoPlugData]):
    config_entry: TapoConfigEntry

    def __init__(self, hass: HomeAssistant, entry: TapoConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.data[CONF_HOST]}",
            update_interval=SCAN_INTERVAL,
        )
        self.model: str | None = entry.data.get(CONF_MODEL)
        self.energy = has_energy(self.model)
        self._handler: Any = None

    async def _async_call(self, fn: Callable[[Any], Awaitable[Any]]) -> Any:
        """Run a request, logging in again once if it fails.

        Sessions expire, and a plug that lost power has forgotten them. Only one retry: every failed login counts
        toward the plug's lockout, so a real password problem has to stop here and go to the re-login step.
        """
        for attempt in range(2):
            try:
                if self._handler is None:
                    data = self.config_entry.data
                    self._handler = await async_connect(
                        data[CONF_HOST], data[CONF_USERNAME], data[CONF_PASSWORD], self.model
                    )
                return await fn(self._handler)
            except Exception as err:
                self._handler = None
                if attempt == 1 or is_auth_error(err) and "HASH_MISMATCH" in str(err):
                    raise
        return None  # not reached

    async def _async_update_data(self) -> TapoPlugData:
        try:
            info = (await self._async_call(lambda h: h.get_device_info())).to_dict()
            data = TapoPlugData(is_on=bool(info.get("device_on")), info=info)
            if self.energy:
                data.power = (await self._async_call(lambda h: h.get_current_power())).to_dict().get("current_power")
                usage = (await self._async_call(lambda h: h.get_energy_usage())).to_dict()
                if usage.get("today_energy") is not None:
                    data.today_kwh = usage["today_energy"] / 1000  # the plug reports Wh
        except Exception as err:
            if is_auth_error(err):
                raise ConfigEntryAuthFailed(str(err)) from err
            raise UpdateFailed(f"{self.config_entry.data[CONF_HOST]}: {err}") from err
        return data

    async def async_set_on(self, on: bool) -> None:
        await self._async_call(lambda h: h.on() if on else h.off())
        # The plug accepted the command, so show it now. A refresh request is debounced and left the switch showing
        # the old state for up to 10 s; the next poll still reads the real state back.
        if self.data:
            self.data.is_on = on
            self.async_update_listeners()
        await self.async_request_refresh()
