"""Data coordinator for the Budget Thuis integration."""

from __future__ import annotations

import logging
from datetime import date

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import BudgetThuisClient, BudgetThuisError, UsageSummary
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN

LOGGER = logging.getLogger(__name__)


class BudgetThuisCoordinator(DataUpdateCoordinator[UsageSummary]):
    """Coordinate Budget Thuis usage updates."""

    def __init__(self, hass: HomeAssistant, client: BudgetThuisClient) -> None:
        super().__init__(
            hass,
            LOGGER,
            name=DOMAIN,
            update_interval=DEFAULT_SCAN_INTERVAL,
        )
        self._client = client

    async def _async_update_data(self) -> UsageSummary:
        """Fetch current monthly usage."""
        month = date.today().replace(day=1).isoformat()
        try:
            return await self._client.async_get_usage(month)
        except BudgetThuisError as err:
            raise UpdateFailed(str(err)) from err
