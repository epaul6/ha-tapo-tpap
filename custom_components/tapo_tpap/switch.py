"""The plug's on/off switch."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import TapoConfigEntry
from .entity import TapoPlugEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: TapoConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([TapoPlugSwitch(entry.runtime_data, "switch")])


class TapoPlugSwitch(TapoPlugEntity, SwitchEntity):
    _attr_name = None  # takes the device's name
    _attr_device_class = SwitchDeviceClass.OUTLET

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.is_on if self.coordinator.data else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_on(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_on(False)
