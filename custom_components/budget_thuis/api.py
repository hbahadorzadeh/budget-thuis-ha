"""Budget Thuis web client and usage parser."""

from __future__ import annotations

import json
import logging
import re
from collections import OrderedDict
from dataclasses import dataclass
from datetime import date
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urljoin

from aiohttp import ClientError, ClientResponseError, ClientSession

from .const import ACCOUNTS_BASE_URL, DASHBOARD_BASE_URL

LOGGER = logging.getLogger(__name__)


class BudgetThuisError(Exception):
    """Base error for Budget Thuis failures."""


class BudgetThuisAuthError(BudgetThuisError):
    """Raised when authentication fails."""


class BudgetThuisDataError(BudgetThuisError):
    """Raised when the usage payload cannot be parsed."""


class LoginFormParser(HTMLParser):
    """Extract the first useful login form and its hidden fields."""

    def __init__(self) -> None:
        super().__init__()
        self._in_form = False
        self.action: str | None = None
        self.inputs: dict[str, str] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {key: value or "" for key, value in attrs}

        if tag == "form":
            action = attr_map.get("action", "")
            method = attr_map.get("method", "").lower()
            if method == "post" or "inloggen" in action:
                self._in_form = True
                self.action = action or "/inloggen"

        if self._in_form and tag == "input":
            name = attr_map.get("name")
            if name:
                self.inputs[name] = attr_map.get("value", "")

    def handle_endtag(self, tag: str) -> None:
        if tag == "form" and self._in_form:
            self._in_form = False


@dataclass(slots=True)
class UsageDay:
    """Daily Budget Thuis usage values."""

    date: str
    normal_kwh: float
    low_kwh: float
    normal_return_kwh: float
    low_return_kwh: float

    @property
    def total_kwh(self) -> float:
        """Return total consumed kWh."""
        return self.normal_kwh + self.low_kwh

    @property
    def total_return_kwh(self) -> float:
        """Return total delivered-back kWh."""
        return self.normal_return_kwh + self.low_return_kwh

    def as_dict(self) -> dict[str, Any]:
        """Return a serializable dict."""
        return {
            "date": self.date,
            "normal_kwh": self.normal_kwh,
            "low_kwh": self.low_kwh,
            "total_kwh": self.total_kwh,
            "normal_return_kwh": self.normal_return_kwh,
            "low_return_kwh": self.low_return_kwh,
            "total_return_kwh": self.total_return_kwh,
        }


@dataclass(slots=True)
class UsageSummary:
    """Monthly usage summary."""

    contract_id: str
    month: str
    days: list[UsageDay]

    @property
    def total_kwh(self) -> float:
        """Return monthly consumed kWh."""
        return round(sum(day.total_kwh for day in self.days), 3)

    @property
    def normal_kwh(self) -> float:
        """Return monthly normal-tariff consumed kWh."""
        return round(sum(day.normal_kwh for day in self.days), 3)

    @property
    def low_kwh(self) -> float:
        """Return monthly low-tariff consumed kWh."""
        return round(sum(day.low_kwh for day in self.days), 3)

    @property
    def total_return_kwh(self) -> float:
        """Return monthly delivered-back kWh."""
        return round(sum(day.total_return_kwh for day in self.days), 3)

    @property
    def average_daily_kwh(self) -> float:
        """Return average consumed kWh for days in the payload."""
        if not self.days:
            return 0
        return round(self.total_kwh / len(self.days), 3)

    @property
    def day_count(self) -> int:
        """Return number of days represented in the summary."""
        return len(self.days)

    def as_dict(self) -> dict[str, Any]:
        """Return a serializable dict."""
        return {
            "contract_id": self.contract_id,
            "month": self.month,
            "total_kwh": self.total_kwh,
            "normal_kwh": self.normal_kwh,
            "low_kwh": self.low_kwh,
            "total_return_kwh": self.total_return_kwh,
            "average_daily_kwh": self.average_daily_kwh,
            "day_count": self.day_count,
            "days": [day.as_dict() for day in self.days],
        }


def parse_login_form(html: str) -> tuple[str, dict[str, str]]:
    """Parse login form action and hidden fields from HTML."""
    parser = LoginFormParser()
    parser.feed(html)

    if not parser.action:
        raise BudgetThuisAuthError("Could not find Budget Thuis login form")

    return parser.action, parser.inputs


def is_authenticated_page(html: str) -> bool:
    """Return whether the HTML looks like an authenticated dashboard page."""
    return "/energie/uitloggen" in html or "class=\"logout\"" in html


def extract_contract_ids(html: str) -> list[str]:
    """Extract usage contract IDs from Budget Thuis dashboard HTML."""
    contract_ids: list[str] = []
    seen: set[str] = set()

    patterns = (
        r'data-contract-id=["\'](?P<id>\d+)["\']',
        r"/energie/verbruik/overzicht/(?P<id>\d+)",
    )

    for pattern in patterns:
        for match in re.finditer(pattern, html):
            contract_id = match.group("id")
            if contract_id not in seen:
                seen.add(contract_id)
                contract_ids.append(contract_id)

    return contract_ids


def extract_chart_rows(payload: dict[str, Any] | str) -> list[dict[str, Any]]:
    """Extract amCharts chart.data rows from the API HTML payload."""
    html = payload.get("html", "") if isinstance(payload, dict) else payload
    match = re.search(r"chart\.data\s*=\s*(\[[\s\S]*?\]);", html)
    if not match:
        raise BudgetThuisDataError("Could not find chart.data in Budget Thuis payload")

    try:
        rows = json.loads(match.group(1))
    except json.JSONDecodeError as err:
        raise BudgetThuisDataError("Could not decode Budget Thuis chart data") from err

    if not isinstance(rows, list):
        raise BudgetThuisDataError("Budget Thuis chart data was not a list")

    return rows


def normalize_usage_rows(
    rows: list[dict[str, Any]], contract_id: str, month: str
) -> UsageSummary:
    """Normalize chart rows into one daily reading per date."""
    by_day: dict[str, UsageDay] = {}

    for row in rows:
        raw_date = row.get("date")
        if not isinstance(raw_date, str) or len(raw_date) < 10:
            continue

        usage_day = UsageDay(
            date=raw_date[:10],
            normal_kwh=float(row.get("normal") or 0),
            low_kwh=float(row.get("low") or 0),
            normal_return_kwh=float(row.get("normal_return") or 0),
            low_return_kwh=float(row.get("low_return") or 0),
        )

        # The endpoint can emit duplicate zero rows. Prefer the row with actual data.
        existing = by_day.get(usage_day.date)
        if existing is None or usage_day.total_kwh > existing.total_kwh:
            by_day[usage_day.date] = usage_day

    ordered = OrderedDict(sorted(by_day.items()))
    return UsageSummary(
        contract_id=contract_id, month=month, days=list(ordered.values())
    )


class BudgetThuisClient:
    """Async client for Budget Thuis dashboard usage endpoints."""

    def __init__(
        self,
        session: ClientSession,
        username: str,
        password: str,
        contract_id: str | None = None,
    ) -> None:
        self._session = session
        self._username = username
        self._password = password
        self._contract_id = contract_id

    @property
    def contract_id(self) -> str | None:
        """Return the selected or discovered contract ID."""
        return self._contract_id

    async def async_login(self) -> None:
        """Log in to the Budget Thuis dashboard."""
        overview_url = self._contract_overview_url()

        try:
            async with self._session.get(overview_url) as response:
                response.raise_for_status()
                html = await response.text()
                referer = str(response.url)

            try:
                action, fields = parse_login_form(html)
            except BudgetThuisAuthError:
                if is_authenticated_page(html):
                    return
                raise

            fields["Username"] = self._username
            fields["Password"] = self._password
            fields.setdefault("button", "login")

            login_url = urljoin(ACCOUNTS_BASE_URL, action)
            async with self._session.post(
                login_url,
                data=fields,
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Origin": ACCOUNTS_BASE_URL,
                    "Referer": referer,
                },
                allow_redirects=True,
            ) as response:
                response.raise_for_status()
                if "inloggen" in str(response.url).lower():
                    raise BudgetThuisAuthError("Budget Thuis login failed")
                await response.read()
        except BudgetThuisError:
            raise
        except (ClientError, ClientResponseError) as err:
            raise BudgetThuisAuthError("Budget Thuis login request failed") from err

    async def async_discover_contract_ids(self) -> list[str]:
        """Discover available energy usage contract IDs from dashboard pages."""
        discovered: list[str] = []
        seen: set[str] = set()

        for path in ("/energie/verbruik/kies-adres", "/energie/overzicht"):
            url = f"{DASHBOARD_BASE_URL}{path}"
            try:
                async with self._session.get(url) as response:
                    if response.status in {401, 403}:
                        await self.async_login()
                        async with self._session.get(url) as retry_response:
                            retry_response.raise_for_status()
                            html = await retry_response.text()
                            final_url = str(retry_response.url)
                    else:
                        response.raise_for_status()
                        html = await response.text()
                        final_url = str(response.url)
            except (ClientError, ClientResponseError) as err:
                raise BudgetThuisError(
                    "Budget Thuis contract discovery request failed"
                ) from err

            for contract_id in [
                *extract_contract_ids(final_url),
                *extract_contract_ids(html),
            ]:
                if contract_id not in seen:
                    seen.add(contract_id)
                    discovered.append(contract_id)

        if discovered and self._contract_id is None:
            self._contract_id = discovered[0]

        return discovered

    async def async_get_usage(
        self, usage_month: str | None = None, usage_type: str = "elk"
    ) -> UsageSummary:
        """Fetch daily electricity usage for a month."""
        if self._contract_id is None:
            await self.async_discover_contract_ids()

        if self._contract_id is None:
            raise BudgetThuisDataError("Could not discover Budget Thuis contract ID")

        month = usage_month or date.today().replace(day=1).isoformat()
        url = (
            f"{DASHBOARD_BASE_URL}/energie/verbruik/overzicht/data/"
            f"{self._contract_id}/day/{usage_type}/{month}"
        )

        try:
            async with self._session.post(
                url,
                headers={
                    "Accept": "application/json, text/javascript, */*; q=0.01",
                    "Origin": DASHBOARD_BASE_URL,
                    "Referer": (
                        f"{DASHBOARD_BASE_URL}/energie/verbruik/overzicht/"
                        f"{self._contract_id}"
                    ),
                    "X-Requested-With": "XMLHttpRequest",
                },
            ) as response:
                if response.status in {401, 403}:
                    await self.async_login()
                    return await self.async_get_usage(month, usage_type)

                response.raise_for_status()
                payload = await response.json(content_type=None)
        except BudgetThuisError:
            raise
        except (ClientError, ClientResponseError) as err:
            raise BudgetThuisError("Budget Thuis usage request failed") from err

        rows = extract_chart_rows(payload)
        return normalize_usage_rows(rows, self._contract_id, month)

    async def async_test_credentials(self) -> None:
        """Validate credentials and contract access."""
        await self.async_login()
        if self._contract_id is None:
            await self.async_discover_contract_ids()
        await self.async_get_usage()

    def _contract_overview_url(self) -> str:
        """Return the login bootstrap URL."""
        if self._contract_id is None:
            return f"{DASHBOARD_BASE_URL}/energie/overzicht"
        return f"{DASHBOARD_BASE_URL}/energie/verbruik/overzicht/{self._contract_id}"
