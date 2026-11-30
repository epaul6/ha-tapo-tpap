"""Shared base for the plug's entities: one device per plug."""

from __future__ import annotations

from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import TapoPlugCoordinator


class TapoPlugEntity(CoordinatorEntity[TapoPlugCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: TapoPlugCoordinator, key: str) -> None:
        super().__init__(coordinator)
        mac = coordinator.config_entry.unique_id
        info = coordinator.data.info if coordinator.data else {}
        self._attr_unique_id = f"{mac}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, mac)},
            connections={(CONNECTION_NETWORK_MAC, mac)},
            manufacturer="TP-Link",
            model=info.get("model") or coordinator.model,
            name=info.get("nickname") or coordinator.config_entry.title,
            sw_version=info.get("fw_ver"),
            hw_version=info.get("hw_ver"),
        )
