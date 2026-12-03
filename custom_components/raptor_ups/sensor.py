"""Tutti i sensori del firmware (sensor della discovery MQTT)."""
from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import RaptorEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        RaptorSensor(coordinator, desc)
        for desc in coordinator.entities
        if desc.get("platform") == "sensor"
    )


def _enum_or_none(enum_cls, value: str | None):
    if not value:
        return None
    try:
        return enum_cls(value)
    except ValueError:
        return None


class RaptorSensor(RaptorEntity, SensorEntity):
    def __init__(self, coordinator, desc: dict[str, Any]) -> None:
        super().__init__(coordinator, desc)
        self._attr_native_unit_of_measurement = desc.get("unit")
        self._attr_device_class = _enum_or_none(SensorDeviceClass, desc.get("device_class"))
        self._attr_state_class = _enum_or_none(SensorStateClass, desc.get("state_class"))
        # numerico = ha unita', classe di stato o device_class (gli altri sono testo)
        self._numeric = bool(
            desc.get("unit") or desc.get("state_class") or desc.get("device_class")
        )

    @property
    def native_value(self):
        raw = self._raw
        if raw is None or not self._numeric:
            return raw
        try:
            number = float(raw)
        except ValueError:
            return None
        return int(number) if number.is_integer() and "." not in raw else number
