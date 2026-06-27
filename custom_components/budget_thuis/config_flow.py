"""Config flow for Budget Thuis."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import BudgetThuisAuthError, BudgetThuisClient, BudgetThuisError
from .const import CONF_CONTRACT_ID, DOMAIN


class BudgetThuisConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a Budget Thuis config flow."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            contract_id = str(user_input.get(CONF_CONTRACT_ID) or "").strip() or None
            username = str(user_input[CONF_USERNAME]).strip()
            password = str(user_input[CONF_PASSWORD])

            session = async_create_clientsession(self.hass)
            client = BudgetThuisClient(session, username, password, contract_id)

            try:
                await client.async_test_credentials()
            except BudgetThuisAuthError:
                errors["base"] = "invalid_auth"
            except BudgetThuisError:
                errors["base"] = "cannot_connect"
            except Exception:
                errors["base"] = "unknown"
            else:
                discovered_contract_id = client.contract_id
                if discovered_contract_id is None:
                    errors["base"] = "no_contract"
                    return self.async_show_form(
                        step_id="user",
                        data_schema=self._schema(),
                        errors=errors,
                    )

                await self.async_set_unique_id(discovered_contract_id)
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    title=f"Budget Thuis {discovered_contract_id}",
                    data={
                        CONF_USERNAME: username,
                        CONF_PASSWORD: password,
                        CONF_CONTRACT_ID: discovered_contract_id,
                    },
                )

        return self.async_show_form(
            step_id="user", data_schema=self._schema(), errors=errors
        )

    def _schema(self) -> vol.Schema:
        """Return config flow schema."""
        schema = vol.Schema(
            {
                vol.Required(CONF_USERNAME): str,
                vol.Required(CONF_PASSWORD): str,
                vol.Optional(CONF_CONTRACT_ID): str,
            }
        )
        return schema
