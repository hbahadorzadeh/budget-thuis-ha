"""Constants for the Budget Thuis integration."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "budget_thuis"

CONF_CONTRACT_ID = "contract_id"

ACCOUNTS_BASE_URL = "https://accounts.budgetthuis.nl"
DASHBOARD_BASE_URL = "https://mijn.budgetthuis.nl"

DEFAULT_SCAN_INTERVAL = timedelta(hours=6)

ATTR_NORMAL_KWH = "normal_kwh"
ATTR_LOW_KWH = "low_kwh"
ATTR_TOTAL_RETURN_KWH = "total_return_kwh"
ATTR_AVERAGE_DAILY_KWH = "average_daily_kwh"
ATTR_DAY_COUNT = "day_count"
ATTR_MONTH = "month"
