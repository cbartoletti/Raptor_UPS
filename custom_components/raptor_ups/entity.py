"""Entita' base: DeviceInfo e unique_id con revisione, come la discovery MQTT del firmware."""
from __future__ import annotations

from typing import Any

from homeassistant.const import EntityCategory
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_CFG_REV, CONF_SERIAL, DOMAIN
from .coordinator import RaptorCoordinator


class RaptorEntity(CoordinatorEntity[RaptorCoordinator]):
    """Una entita' descritta dal firmware in /api/entities."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: RaptorCoordinator, desc: dict[str, Any]) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        serial = entry.data[CONF_SERIAL]
        rev = entry.data.get(CONF_CFG_REV, 0)

        self._ent_id: str = desc["id"]
        self._attr_name = desc["name"]
        # stesso schema dell'unique_id MQTT: <device_id>_<ID>_r<N> (nuovo a ogni ENT_CFG_REV)
        self._attr_unique_id = f"{serial}_{self._ent_id}_r{rev}"
        if desc.get("icon"):
            self._attr_icon = desc["icon"]
        if desc.get("diagnostic"):
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        self._attr_entity_registry_enabled_default = bool(desc.get("enabled", True))

        manufacturer, model, serial_number = coordinator.device_identity()
        # La versione firmware del gateway non e' nel device: e' l'entita' diagnostica FIRMWARE
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, serial)},
            name=f"Raptor-UPS {serial}",
            manufacturer=manufacturer,
            model=model,
            serial_number=serial_number,
            configuration_url=f"http://{entry.data['host']}/",
        )

    @property
    def _raw(self) -> str | None:
        return self.coordinator.value(self._ent_id)
