"""Coordinator: legge /api/status e tiene aggiornato l'elenco entita' di /api/entities."""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import RaptorApiError, async_get_entities, async_get_info, async_get_status
from .const import CONF_CFG_REV, CONF_SERIAL, DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class RaptorCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Aggiorna lo stato dell'UPS e rileva il cambio di cfg_rev."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
        )
        self.info: dict[str, Any] = {}
        # descrittori delle entita' (id, nome, piattaforma, unita', categoria, abilitata...)
        self.entities: list[dict[str, Any]] = []
        self._entities_rev: int | None = None
        self._reload_scheduled = False
        self._device_ident: tuple[str | None, str | None, str | None] | None = None
        self.watch_rev = False   # attivato da __init__ dopo il primo setup

    # --- valori dell'UPS letti dal firmware (come le entita' MQTT omonime) ---
    def value(self, ent_id: str) -> str | None:
        data = self.data or {}
        return (data.get("entities") or {}).get(ent_id)

    def device_identity(self) -> tuple[str | None, str | None, str | None]:
        """Costruttore, modello e matricola vengono dall'UPS APC (stringhe USB), come in MQTT."""
        return (
            self.value("PRODUTTORE") or "ipbuild",
            self.value("MODELLO") or self.info.get("model"),
            self.value("SERIALE"),
        )

    async def _async_update_data(self) -> dict[str, Any]:
        session = async_get_clientsession(self.hass)
        host = self.config_entry.data[CONF_HOST]

        try:
            self.info = await async_get_info(session, host)
            new_rev = self.info.get("cfg_rev", 0)

            # l'elenco entita' si rilegge al primo giro e a ogni cambio di cfg_rev
            if not self.entities or new_rev != self._entities_rev:
                desc = await async_get_entities(session, host)
                self.entities = desc.get("entities", [])
                self._entities_rev = new_rev

            status = await async_get_status(session, host)
        except RaptorApiError as err:
            raise UpdateFailed(str(err)) from err

        # Il firmware e' stato aggiornato con ENT_CFG_REV nuovo: serve ricreare le entita'
        if (
            self.watch_rev
            and new_rev != self.config_entry.data.get(CONF_CFG_REV)
            and not self._reload_scheduled
        ):
            self._reload_scheduled = True
            _LOGGER.warning(
                "cfg_rev cambiato (%s -> %s): ricreo le entita'",
                self.config_entry.data.get(CONF_CFG_REV),
                new_rev,
            )
            self.hass.async_create_task(
                self.hass.config_entries.async_reload(self.config_entry.entry_id)
            )

        self.data = status          # serve a value() qui sotto
        self._sync_device_registry()
        return status

    def _sync_device_registry(self) -> None:
        """Costruttore/modello/matricola arrivano dall'UPS dopo l'avvio: aggiorna il dispositivo."""
        ident = self.device_identity()
        if ident == self._device_ident:
            return
        first = self._device_ident is None
        self._device_ident = ident
        if first:
            return      # le entita' nascono gia' con questi valori (DeviceInfo)

        registry = dr.async_get(self.hass)
        device = registry.async_get_device(
            identifiers={(DOMAIN, self.config_entry.data[CONF_SERIAL])}
        )
        if device is not None:
            manufacturer, model, serial = ident
            registry.async_update_device(
                device.id, manufacturer=manufacturer, model=model, serial_number=serial
            )
