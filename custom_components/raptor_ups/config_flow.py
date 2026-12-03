"""Config flow: scoperta zeroconf (_apcups._tcp) e inserimento manuale."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

from .api import RaptorApiError, async_get_info
from .const import CONF_CFG_REV, CONF_ENT_SCHEMA, CONF_SERIAL, DOMAIN, ENT_SCHEMA


class RaptorUpsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Gestisce la configurazione del gateway Raptor UPS."""

    VERSION = 1

    def __init__(self) -> None:
        self._host: str | None = None
        self._name: str = "Raptor UPS"
        self._info: dict[str, Any] = {}

    async def _async_fetch_info(self, host: str) -> dict[str, Any]:
        """Interroga il gateway; solleva RaptorApiError se non risponde."""
        session = async_get_clientsession(self.hass)
        return await async_get_info(session, host)

    def _entry_data(self) -> dict[str, Any]:
        return {
            CONF_HOST: self._host,
            CONF_SERIAL: self._info.get("serial"),
            CONF_CFG_REV: self._info.get("cfg_rev"),
            CONF_ENT_SCHEMA: self._info.get("ent_schema", ENT_SCHEMA),
        }

    # ------------------------------------------------------------------
    # Inserimento manuale
    # ------------------------------------------------------------------
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            try:
                info = await self._async_fetch_info(host)
            except RaptorApiError:
                errors["base"] = "cannot_connect"
            else:
                self._host = host
                self._info = info
                self._name = info.get("name") or "Raptor UPS"
                await self.async_set_unique_id(
                    info.get("serial") or info.get("device_id") or host
                )
                self._abort_if_unique_id_configured(updates={CONF_HOST: host})
                return self.async_create_entry(
                    title=self._name, data=self._entry_data()
                )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_HOST): str}),
            errors=errors,
        )

    # ------------------------------------------------------------------
    # Scoperta automatica
    # ------------------------------------------------------------------
    async def async_step_zeroconf(
        self, discovery_info: ZeroconfServiceInfo
    ) -> ConfigFlowResult:
        host = discovery_info.host
        self._name = discovery_info.name.split(".")[0]

        try:
            self._info = await self._async_fetch_info(host)
        except RaptorApiError:
            return self.async_abort(reason="cannot_connect")

        # id stabile: seriale dall'API, poi TXT record, poi nome mDNS
        unique_id = (
            self._info.get("serial")
            or discovery_info.properties.get("device_id")
            or self._name
        )
        await self.async_set_unique_id(unique_id)
        # gia' configurato: aggiorna solo l'IP (DHCP) e interrompi
        self._abort_if_unique_id_configured(updates={CONF_HOST: host})

        self._host = host
        self.context["title_placeholders"] = {"name": self._name}
        return await self.async_step_discovery_confirm()

    async def async_step_discovery_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(
                title=self._name, data=self._entry_data()
            )

        self._set_confirm_only()
        return self.async_show_form(
            step_id="discovery_confirm",
            description_placeholders={"name": self._name, "host": self._host},
        )