"""Power and today's energy on plugs that measure them, plus Wi-Fi signal on every plug."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import SIGNAL_STRENGTH_DECIBELS_MILLIWATT, EntityCategory, UnitOfEnergy, UnitOfPower
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import TapoConfigEntry, TapoPlugCoordinator, TapoPlugData
from .entity import TapoPlugEntity


@dataclass(frozen=True, kw_only=True)
class TapoSensorDescription(SensorEntityDescription):
    value: Callable[[TapoPlugData], float | None]
    energy_only: bool = False


SENSORS = (
    TapoSensorDescription(
        key="power",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        value=lambda d: d.power,
        energy_only=True,
    ),
    TapoSensorDescription(
        key="today_energy",
        translation_key="today_energy",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=3,
        value=lambda d: d.today_kwh,
        energy_only=True,
    ),
    TapoSensorDescription(
        key="signal",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value=lambda d: d.info.get("rssi"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: TapoConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        TapoPlugSensor(coordinator, desc) for desc in SENSORS if coordinator.energy or not desc.energy_only
    )


class TapoPlugSensor(TapoPlugEntity, SensorEntity):
    entity_description: TapoSensorDescription

    def __init__(self, coordinator: TapoPlugCoordinator, description: TapoSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float | None:
        return self.entity_description.value(self.coordinator.data) if self.coordinator.data else None
