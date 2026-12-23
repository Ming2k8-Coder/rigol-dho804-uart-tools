# Rigol DHO804 Front-Panel UART Tools

Reverse-engineered **UART (`/dev/ttyS0`)** protocol and Python tooling for the **Rigol DHO804 / DHO900** front-panel buttons, rotary encoders, and LEDs.

## Protocol Summary

- **Serial Port:** `/dev/ttyS0`
- **Frame Format (5 bytes):** `fa <cmd> <val> <crc7> af`
- **Checksum:** **CRC-7 MMC** (`poly = 0x09`, `init = 0x00`) over `[cmd, val]`
- **LED Control:** 3 independent 8-bit bitmask banks (`0x01`, `0x02`, `0x03`). Updating one bank preserves the other two banks.

See [DHO804_UART_KEYMAP.md](DHO804_UART_KEYMAP.md) for the complete button, encoder, and LED bitmask tables.

## Tools

- **`uart_led.py`** — Control front-panel LEDs directly over `/dev/ttyS0` (no SCPI):
  ```bash
  python uart_led.py ch1 ch2 run
  python uart_led.py all_off
  python uart_led.py all_on
  python uart_led.py --scan --delay 1.0
  ```
- **`logcat_analyzer.py`** — Live `logcat` decoder for `WATCHDOG: UART READ` frames (buttons + rotary encoders) and full logcat summary:
  ```bash
  python logcat_analyzer.py
  python logcat_analyzer.py --dump
  ```
- **`uart_watch.py`** — Minimal real-time UART frame watcher (filters out `0x08` idle/heartbeat).
- **`led_cli.py` / `test_leds.py`** — SCPI-based (`:5555`) channel/run/stop/single LED helpers.
