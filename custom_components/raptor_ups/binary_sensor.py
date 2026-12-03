"""Tutti i binary sensor del firmware (binary_sensor della discovery MQTT)."""
from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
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
        RaptorBinarySensor(coordinator, desc)
        for desc in coordinator.entities
        if desc.get("platform") == "binary_sensor"
    )


class RaptorBinarySensor(RaptorEntity, BinarySensorEntity):
    def __init__(self, coordinator, desc: dict[str, Any]) -> None:
        super().__init__(coordinator, desc)
        try:
            self._attr_device_class = (
                BinarySensorDeviceClass(desc["device_class"]) if desc.get("device_class") else None
            )
        except ValueError:
            self._attr_device_class = None

    @property
    def is_on(self) -> bool | None:
        raw = self._raw
        if raw is None:
            return None
        return raw == "ON"      # payload_on / payload_off della discovery MQTT
