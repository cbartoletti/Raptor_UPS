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


class RaptorConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._host: str | None = None
        self._info: dict[str, Any] = {}

    async def _fetch(self, host: str) -> bool:
        try:
            self._info = await async_get_info(async_get_clientsession(self.hass), host)
        except RaptorApiError:
            return False
        self._host = host
        return bool(self._info.get("serial"))

    async def async_step_zeroconf(self, discovery_info: ZeroconfServiceInfo) -> ConfigFlowResult:
        host = str(discovery_info.host)
        if not await self._fetch(host):
            return self.async_abort(reason="cannot_connect")

        # unique_id = serial: se il dispositivo e' gia' configurato aggiorna solo l'IP
        await self.async_set_unique_id(self._info["serial"])
        self._abort_if_unique_id_configured(updates={CONF_HOST: host})

        self.context["title_placeholders"] = {"name": self._info["serial"]}
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self._create_entry()
        return self.async_show_form(
            step_id="confirm",
            description_placeholders={"name": self._info["serial"], "host": self._host},
        )

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            if await self._fetch(user_input[CONF_HOST]):
                await self.async_set_unique_id(self._info["serial"])
                self._abort_if_unique_id_configured(updates={CONF_HOST: self._host})
                return self._create_entry()
            errors["base"] = "cannot_connect"

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_HOST): str}),
            errors=errors,
        )

    def _create_entry(self) -> ConfigFlowResult:
        return self.async_create_entry(
            title=f"Raptor-UPS {self._info['serial']}",
            data={
                CONF_HOST: self._host,
                CONF_SERIAL: self._info["serial"],
                CONF_CFG_REV: self._info.get("cfg_rev", 0),
                CONF_ENT_SCHEMA: ENT_SCHEMA,
            },
        )
