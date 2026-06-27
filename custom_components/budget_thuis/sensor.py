"""Sensors for Budget Thuis electricity usage."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfEnergy
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import UsageSummary
from .const import (
    ATTR_AVERAGE_DAILY_KWH,
    ATTR_DAY_COUNT,
    ATTR_LOW_KWH,
    ATTR_MONTH,
    ATTR_NORMAL_KWH,
    ATTR_TOTAL_RETURN_KWH,
    CONF_CONTRACT_ID,
    DOMAIN,
)
from .coordinator import BudgetThuisCoordinator


@dataclass(frozen=True, kw_only=True)
class BudgetThuisSensorEntityDescription(SensorEntityDescription):
    """Budget Thuis sensor description."""

    value_fn: Callable[[UsageSummary], float | int]


SENSORS: tuple[BudgetThuisSensorEntityDescription, ...] = (
    BudgetThuisSensorEntityDescription(
        key="monthly_total_usage",
        translation_key="monthly_total_usage",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data.total_kwh,
    ),
    BudgetThuisSensorEntityDescription(
        key="monthly_normal_usage",
        translation_key="monthly_normal_usage",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data.normal_kwh,
    ),
    BudgetThuisSensorEntityDescription(
        key="monthly_low_usage",
        translation_key="monthly_low_usage",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data.low_kwh,
    ),
    BudgetThuisSensorEntityDescription(
        key="monthly_return",
        translation_key="monthly_return",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data.total_return_kwh,
    ),
    BudgetThuisSensorEntityDescription(
        key="average_daily_usage",
        translation_key="average_daily_usage",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.average_daily_kwh,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Budget Thuis sensors."""
    coordinator: BudgetThuisCoordinator = entry.runtime_data
    contract_id = entry.data[CONF_CONTRACT_ID]
    async_add_entities(
        BudgetThuisSensor(coordinator, entry.entry_id, contract_id, description)
        for description in SENSORS
    )


class BudgetThuisSensor(CoordinatorEntity[BudgetThuisCoordinator], SensorEntity):
    """Budget Thuis usage sensor."""

    entity_description: BudgetThuisSensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: BudgetThuisCoordinator,
        entry_id: str,
        contract_id: str,
        description: BudgetThuisSensorEntityDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry_id}_{description.key}"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, contract_id)},
            "manufacturer": "Budget Thuis",
            "name": f"Budget Thuis {contract_id}",
        }

    @property
    def native_value(self) -> float | int | None:
        """Return the sensor value."""
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return useful monthly rollup attributes."""
        data = self.coordinator.data
        if data is None:
            return None

        attrs: dict[str, Any] = {
            ATTR_MONTH: data.month,
            ATTR_DAY_COUNT: data.day_count,
        }

        if self.entity_description.key == "monthly_total_usage":
            attrs.update(
                {
                    ATTR_NORMAL_KWH: data.normal_kwh,
                    ATTR_LOW_KWH: data.low_kwh,
                    ATTR_TOTAL_RETURN_KWH: data.total_return_kwh,
                    ATTR_AVERAGE_DAILY_KWH: data.average_daily_kwh,
                    "days": [day.as_dict() for day in data.days],
                }
            )

        return attrs
