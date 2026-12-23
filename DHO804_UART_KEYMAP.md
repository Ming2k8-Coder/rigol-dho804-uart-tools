# Rigol DHO804 Front-Panel UART Keymap

Decoded from `WATCHDOG: UART READ C <hex>` in Android `logcat` and cross-referenced with `PanelKeyCode.smali` (`Sparrow-Extended-UI`).

## Frame Format

Each front-panel event is a **5-byte** UART frame:

```text
fa  <byte1>  <byte2>  <crc>  af
```

- `fa`: Frame header
- `af`: Frame footer
- **Buttons:** `byte1` is the scan index, `byte2` is the `PanelKeyCode` (`0x00` = `RELEASE`).
- **Rotary Encoders (`0x30 <= byte1 <= 0x4F`):** `byte2` encodes both the knob (high nibble) and action (low nibble: `0x0a` = `CW`, `0x0b` = `CCW`, `0x0c` = `PRESSED`, `0x00` = `RELEASE`).

---

## Rotary Encoders (7 Knobs)

| High Nibble (`byte2 & 0xF0`) | Knob Name | `CW` (`*a`) | `CCW` (`*b`) | `PRESSED` (`*c`) |
| :--- | :--- | :--- | :--- | :--- |
| `0x80` | `KNOB_HORIZONTAL_POS` | `0x8a` (`scan=0x43`) | `0x8b` (`scan=0x44`) | `0x8c` (`scan=0x42`) |
| `0x90` | `KNOB_VERTICAL_POS` | `0x9a` (`scan=0x40`) | `0x9b` (`scan=0x41`) | `0x9c` (`scan=0x3f`) |
| `0xA0` | `KNOB_FUNC2` | `0xaa` (`scan=0x3d`) | `0xab` (`scan=0x3e`) | `0xac` (`scan=0x3c`) |
| `0xB0` | `KNOB_FUNC1` | `0xba` (`scan=0x3a`) | `0xbb` (`scan=0x3b`) | `0xbc` (`scan=0x39`) |
| `0xC0` | `KNOB_HORIZONTAL_SCALE` | `0xca` (`scan=0x37`) | `0xcb` (`scan=0x38`) | `0xcc` (`scan=0x36`) |
| `0xD0` | `KNOB_VERTICAL_LEVEL` | `0xda` (`scan=0x34`) | `0xdb` (`scan=0x35`) | `0xdc` (`scan=0x33`) |
| `0xE0` | `KNOB_TRIG` | `0xea` (`scan=0x31`) | `0xeb` (`scan=0x32`) | `0xec` (`scan=0x30`) |

---

## Verified Push Buttons

| `byte2` (KeyCode) | Key Name | `scan` (`byte1`) | Notes |
| :--- | :--- | :--- | :--- |
| `0x04` | `KEY_NAVIGATE` | `0x10` | DHO804 override (DHO900: `KEY_ACQUIRE`) |
| `0x05` | `KEY_MENU` | `0x15` | DHO804 override (DHO900: `KEY_SEARCH`) |
| `0x0c` | `KEY_RUN_STOP` | `0x08` | Also appears in `0x08` status frames |
| `0x13` | `KEY_TOUCH_LOCK` | `0x13` | |
| `0x14` | `KEY_QUICK` | `0x18` | |
| `0x15` | `KEY_CH1` | `0x04` | |
| `0x16` | `KEY_CH2` | `0x0a` | |
| `0x17` | `KEY_CH3` | `0x0f` | |

---

## Tools

- **Live decoder & logger:** `python d:\Projects\rigol\logcat_analyzer.py` (prints decoded keys/knobs in real time, saves full logcat to `d:\Projects\rigol\logs\`, and prints summary on `Ctrl+C`).
- **Snapshot analyzer:** `python d:\Projects\rigol\logcat_analyzer.py --dump`

---

## Front-Panel LEDs (`/dev/ttyS0`, CRC-7 MMC)

3-bank bitmask frames: `fa <bank_cmd> <bitmask> <crc7([bank_cmd, bitmask])> af`

### Bank 0 (`0x01`)
- `0x01`: `touch` (Touch Lock)
- `0x08`: `func2_vert` (FUNC2 Vertical)
- `0x10`: `func1_inten` (FUNC1 Intensity)
- `0x20`: `func2_horz` (FUNC2 Horizontal)
- `0x40`: `func1_horz` (FUNC1 Horizontal)
- `0x80`: `func1_vert` (FUNC1 Vertical)

### Bank 1 (`0x02`)
- `0x01`: `falling` (Falling Slope)
- `0x02`: `rising` (Rising Slope)
- `0x04`: `ch1` (CH1)
- `0x08`: `ch2` (CH2)
- `0x10`: `ch3` (CH3)
- `0x20`: `ch4` (CH4)
- `0x40`: `single_orange` (Single Orange)
- `0x80`: `single_red` (Single Red)

### Bank 2 (`0x03`)
- `0x01`: `run` (Run/Stop Green)
- `0x02`: `stop` (Run/Stop Red)

### LED Control
- `python d:\Projects\rigol\uart_led.py ch1 run`
- `python d:\Projects\rigol\uart_led.py all_off`
