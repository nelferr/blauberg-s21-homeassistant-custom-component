# Blauberg S21 (Extended) for Home Assistant

Local control and monitoring of a Blauberg S21 ventilation unit over Modbus TCP.

Fork of [marni-xyz's extended version](https://github.com/marni-xyz/homeassistant_blauberg_s21) of
[jvitkauskas' original integration](https://github.com/jvitkauskas/homeassistant_blauberg_s21). It adds fireplace
mode, separate supply and extract percentages for each fan speed, sensors, and more robust handling of the unit's
single network connection. It keeps the `blauberg_s21_ext` domain, so it replaces the marni-xyz version.

## Installation

Requires Home Assistant 2026.11 or newer.

1. In HACS, add `https://github.com/nelferr/blauberg-s21-homeassistant-custom-component` as a custom repository of
   type Integration, and download it.
2. Restart Home Assistant.
3. For a new setup, add **Blauberg S21 Extended** under **Settings > Devices & services**.

## Fan speeds and fireplace mode

Each fan speed has a supply (intake) and an extract percentage. The sliders are in the device's configuration
section, once for normal use and once for fireplace mode.

The **Fireplace mode** switch replaces the unit's percentages with the fireplace set, and turning it off restores the
normal set. Low, medium and high, and automations that choose between them, keep working with the balance in use.

- The set in use follows the unit, so changes made in the vendor app are kept. The other set is stored in Home
  Assistant.
- Only percentages that differ are written, and each write is read back. If the unit cannot be reached halfway, the
  switch's `confirmed` attribute is false and the change is retried at every poll.
- The unit's own boost and fireplace modes have their own percentages, which this does not change.
- Turn fireplace mode off before removing the integration, or the unit keeps the fireplace percentages.
- A reminder is sent once if fireplace mode stays on for 6 hours. Choose the phones and the delay under the
  integration's **Configure** button.

> **Safety:** percentages are fan output, not measured airflow, and a kitchen hood or bathroom fan can still create
> negative pressure. This is a convenience, not a safety device. Keep a working carbon monoxide alarm in the room.

## Report issues

If you have any issues with this integration, please [open an issue](../../issues).

Make sure to include debug logs. See https://www.home-assistant.io/integrations/logger/ for more information on how to enable debug logs.

```
logger:
  default: info
  logs:
    custom_components.blauberg_s21_ext: debug
```

## Contributions are welcome!

If you want to contribute to this please read the [Contribution guidelines](CONTRIBUTING.md)

## Tests

The tests run Home Assistant against a simulated unit, and need 2026.11 or newer too: `pip install pytest-homeassistant-custom-component
"pymodbus>=3.6.0,<4.0"`, then `pytest`.
