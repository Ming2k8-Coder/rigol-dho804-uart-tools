import argparse
import re
import subprocess
import sys

DEVICE = "192.168.137.82:55555"
UART_RE = re.compile(r"UART READ C ([0-9a-fA-F]+)")

TRIGGER_KEYS = {
    "quick": 0x14,
    "menu": 0x05,
    "navigate": 0x04,
    "touch": 0x13,
}

ALL_OFF_HEX = (
    r"\xfa\x01\x00\x0b\xaf"
    r"\xfa\x02\x00\x16\xaf"
    r"\xfa\x03\x00\x1d\xaf"
)


def go_home_and_leds_off() -> None:
    subprocess.run(
        [
            "adb",
            "-s",
            DEVICE,
            "shell",
            f"am start -a android.intent.action.MAIN -c android.intent.category.HOME >/dev/null 2>&1; printf '{ALL_OFF_HEX}' > /dev/ttyS0",
        ],
        check=False,
    )
    print("-> HOME + ALL LEDs OFF", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="Map a Rigol front-panel key to Android HOME + LEDs off")
    ap.add_argument(
        "--key",
        choices=sorted(TRIGGER_KEYS.keys()),
        default="quick",
        help="Front-panel key to trigger HOME (default: quick)",
    )
    args = ap.parse_args()
    target_code = TRIGGER_KEYS[args.key]

    subprocess.run(["adb", "-s", DEVICE, "logcat", "-c"], check=False)
    p = subprocess.Popen(
        ["adb", "-s", DEVICE, "logcat", "-s", "WATCHDOG"],
        stdout=subprocess.PIPE,
        text=True,
        errors="replace",
    )

    buf = []
    print(f"Listening for '{args.key}' (0x{target_code:02x}) -> HOME + LEDs OFF...", flush=True)
    try:
        for line in p.stdout:
            m = UART_RE.search(line)
            if not m:
                continue
            b = int(m.group(1), 16)
            if not buf and b != 0xFA:
                continue
            buf.append(b)
            if len(buf) == 5:
                if buf[4] == 0xAF and buf[2] == target_code:
                    go_home_and_leds_off()
                buf.clear()
    except KeyboardInterrupt:
        p.terminate()
        sys.exit(0)


if __name__ == "__main__":
    main()
