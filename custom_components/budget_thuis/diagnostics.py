"""Diagnostics support for Budget Thuis."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant

from .const import DOMAIN


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics with credentials redacted."""
    data = dict(entry.data)
    data[CONF_USERNAME] = "**REDACTED**"
    data[CONF_PASSWORD] = "**REDACTED**"

    coordinator = entry.runtime_data
    return {
        "entry": data,
        "domain": DOMAIN,
        "last_update_success": coordinator.last_update_success,
        "data": coordinator.data.as_dict() if coordinator.data else None,
    }
