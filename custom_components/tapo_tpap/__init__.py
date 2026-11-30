"""Tapo plugs on newer firmware that only accepts TP-Link's TPAP login.

Home Assistant's built-in TP-Link integration (python-kasa) can't log in to these yet. This talks to the plug on the
local network through the `tapo` library, which can.
"""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .coordinator import TapoConfigEntry, TapoPlugCoordinator

PLATFORMS = [Platform.SENSOR, Platform.SWITCH]


async def async_setup_entry(hass: HomeAssistant, entry: TapoConfigEntry) -> bool:
    coordinator = TapoPlugCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: TapoConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
