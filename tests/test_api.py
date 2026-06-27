"""Tests for Budget Thuis parser helpers."""

from custom_components.budget_thuis.api import (
    extract_chart_rows,
    extract_contract_ids,
    normalize_usage_rows,
)


def test_extract_contract_ids_from_usage_page_marker() -> None:
    """Extract contract ID from the marker present in the captured HAR."""
    html = '<div class="contract-daily-usage" data-contract-id="12345678"></div>'

    assert extract_contract_ids(html) == ["12345678"]


def test_extract_contract_ids_from_usage_links() -> None:
    """Extract contract IDs from usage overview links."""
    html = """
    <a href="/energie/verbruik/overzicht/12345678">Example address</a>
    <a href="https://mijn.budgetthuis.nl/energie/verbruik/overzicht/87654321">
      Other address
    </a>
    """

    assert extract_contract_ids(html) == ["12345678", "87654321"]


def test_extract_chart_rows_from_html_payload() -> None:
    """Extract rows from the mixed JSON/HTML dashboard response."""
    payload = {
        "html": """
        <script>
          chart.data = [{"date":"2026-04-30 00:00:00","normal":8,"low":2}];
        </script>
        """
    }

    assert extract_chart_rows(payload) == [
        {"date": "2026-04-30 00:00:00", "normal": 8, "low": 2}
    ]


def test_normalize_usage_rows_deduplicates_zero_rows() -> None:
    """Prefer non-empty readings when Budget Thuis emits duplicate dates."""
    rows = [
        {
            "date": "2026-04-30 00:00:00",
            "normal": 8,
            "low": 2,
            "normal_return": 0,
            "low_return": 0,
        },
        {
            "date": "2026-04-30 00:00:00",
            "normal": 0,
            "low": 0,
            "normal_return": 0,
            "low_return": 0,
        },
        {
            "date": "2026-04-29 00:00:00",
            "normal": 6,
            "low": 1,
            "normal_return": 0,
            "low_return": 0,
        },
    ]

    summary = normalize_usage_rows(rows, "12345678", "2026-04-01")

    assert summary.total_kwh == 17
    assert summary.normal_kwh == 14
    assert summary.low_kwh == 3
    assert summary.day_count == 2
    assert [day.date for day in summary.days] == ["2026-04-29", "2026-04-30"]
