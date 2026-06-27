# Budget Thuis for Home Assistant

Custom Home Assistant integration for reading Budget Thuis electricity usage from the web dashboard.

The integration logs in to `mijn.budgetthuis.nl`, reads the same usage endpoint used by the dashboard, extracts the embedded chart data, and exposes monthly electricity usage sensors.

## Sensors

- Monthly electricity usage
- Monthly normal tariff usage
- Monthly low tariff usage
- Monthly electricity return
- Average daily usage

The monthly total sensor also exposes the daily rows as a `days` attribute.

## Installation

### HACS custom repository

1. Open HACS.
2. Add this repository as a custom repository.
3. Choose category `Integration`.
4. Install `Budget Thuis`.
5. Restart Home Assistant.

### Manual

Copy `custom_components/budget_thuis` into your Home Assistant `custom_components` directory and restart Home Assistant.

## Configuration

1. Go to **Settings > Devices & services**.
2. Click **Add integration**.
3. Search for **Budget Thuis**.
4. Enter your Budget Thuis email address and password.

The integration discovers the energy contract ID from the dashboard. You can still enter a contract ID manually if you want to force a specific contract.

The contract ID is visible in the Budget Thuis usage URL:

```text
https://mijn.budgetthuis.nl/energie/verbruik/overzicht/12345678
```

In this example, the contract ID is `12345678`.

## Security

Credentials are stored in the Home Assistant config entry, the same pattern used by many custom integrations. Do not commit credentials, cookies, or copied browser requests to this repository.

If you have shared a curl command containing your password or browser session cookies, rotate your Budget Thuis password and sign out existing sessions.

## Development

Install test dependencies:

```bash
python3 -m pip install -e ".[test]"
```

Run tests:

```bash
pytest
```

Run linting:

```bash
ruff check .
```

## Release

Create and push a tag:

```bash
git tag v0.1.0
git push origin v0.1.0
```

The release workflow builds `budget_thuis.zip`, containing the `custom_components/budget_thuis` integration folder.
