"""Budget Thuis Home Assistant integration."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

PLATFORMS: list[str] = ["sensor"]


async def async_setup_entry(
    hass: HomeAssistant, entry: Any
) -> bool:
    """Set up Budget Thuis from a config entry."""
    from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
    from homeassistant.helpers.aiohttp_client import async_create_clientsession

    from .api import BudgetThuisClient
    from .const import CONF_CONTRACT_ID
    from .coordinator import BudgetThuisCoordinator

    session = async_create_clientsession(hass)
    client = BudgetThuisClient(
        session=session,
        username=entry.data[CONF_USERNAME],
        password=entry.data[CONF_PASSWORD],
        contract_id=entry.data[CONF_CONTRACT_ID],
    )
    coordinator = BudgetThuisCoordinator(hass, client)

    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: Any
) -> bool:
    """Unload a Budget Thuis config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
