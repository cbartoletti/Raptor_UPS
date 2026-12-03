"""Integrazione Raptor-UPS (gateway USB HID, modalita' nDNS / zeroconf)."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .const import CONF_CFG_REV, CONF_ENT_SCHEMA, DOMAIN, ENT_SCHEMA
from .coordinator import RaptorCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS = ["sensor", "binary_sensor"]


def _purge_entities(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Cancella dal registro tutte le entita' dell'entry (equivale alle config vuote MQTT)."""
    registry = er.async_get(hass)
    for ent in er.async_entries_for_config_entry(registry, entry.entry_id):
        _LOGGER.debug("Rimuovo %s", ent.entity_id)
        registry.async_remove(ent.entity_id)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    coordinator = RaptorCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    # Revisione entita': se il firmware ne espone una diversa da quella salvata, cancella le
    # vecchie entita' e lascia che le piattaforme ne creino di nuove (unique_id con _r<rev>).
    rev = coordinator.info.get("cfg_rev", 0)
    if entry.data.get(CONF_CFG_REV) != rev or entry.data.get(CONF_ENT_SCHEMA) != ENT_SCHEMA:
        _LOGGER.warning(
            "ENT_CFG_REV %s -> %s (schema %s -> %s): rimuovo le vecchie entita' e creo quelle nuove",
            entry.data.get(CONF_CFG_REV),
            rev,
            entry.data.get(CONF_ENT_SCHEMA),
            ENT_SCHEMA,
        )
        _purge_entities(hass, entry)
        hass.config_entries.async_update_entry(
            entry, data={**entry.data, CONF_CFG_REV: rev, CONF_ENT_SCHEMA: ENT_SCHEMA}
        )

    coordinator.watch_rev = True
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return ok
