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

### Self-hosted Home Assistant

Use this section for Home Assistant OS, Home Assistant Supervised, Home Assistant Container, or Home Assistant Core installs that you manage yourself.

#### Option 1: HACS custom repository

This is the easiest install method for self-hosted instances.

1. Open Home Assistant.
2. Go to **HACS > Integrations**.
3. Open the three-dot menu and choose **Custom repositories**.
4. Add this repository URL:

   ```text
   https://github.com/hbahadorzadeh/budget-thuis-ha
   ```

5. Set the category to **Integration**.
6. Click **Add**.
7. Search for **Budget Thuis** in HACS and install it.
8. Restart Home Assistant.
9. Go to **Settings > Devices & services > Add integration** and search for **Budget Thuis**.

#### Option 2: Manual install

Manual install is useful when you do not run HACS.

1. Find your Home Assistant config directory. It is usually one of:

   ```text
   /config
   /home/homeassistant/.homeassistant
   /usr/share/hassio/homeassistant
   ```

2. Create the `custom_components` directory if it does not exist:

   ```bash
   mkdir -p /config/custom_components
   ```

3. Copy the integration folder into your config directory:

   ```bash
   cp -R custom_components/budget_thuis /config/custom_components/
   ```

   For Home Assistant Container, replace `/config` with the host directory mounted as `/config` in your container.

4. Restart Home Assistant.
5. Clear your browser cache if **Budget Thuis** does not immediately appear in the integration list.
6. Go to **Settings > Devices & services > Add integration** and search for **Budget Thuis**.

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
