import argparse
import subprocess

DEVICE = "192.168.137.82:55555"

BANK0 = {
    "touch": 0x01,
    "func2_vert": 0x08,
    "func1_inten": 0x10,
    "func2_horz": 0x20,
    "func1_horz": 0x40,
    "func1_vert": 0x80,
}

BANK1 = {
    "falling": 0x01,
    "rising": 0x02,
    "ch1": 0x04,
    "ch2": 0x08,
    "ch3": 0x10,
    "ch4": 0x20,
    "single_orange": 0x40,
    "single_red": 0x80,
}

BANK2 = {
    "run": 0x01,
    "stop": 0x02,
}


def crc7_mmc(data: bytes) -> int:
    crc = 0
    for b in data:
        for i in range(8):
            bit = (b >> (7 - i)) & 1
            if ((crc >> 6) & 1) ^ bit:
                crc = ((crc << 1) ^ 0x09) & 0x7F
            else:
                crc = (crc << 1) & 0x7F
    return crc


def send_bank(bank_cmd: int, mask: int) -> None:
    crc = crc7_mmc(bytes([bank_cmd, mask]))
    frame = bytes([0xFA, bank_cmd, mask, crc, 0xAF])
    hex_esc = "".join(f"\\x{b:02x}" for b in frame)
    subprocess.run(
        ["adb", "-s", DEVICE, "shell", f"printf '{hex_esc}' > /dev/ttyS0"],
        check=True,
    )
    print("Sent to /dev/ttyS0:", " ".join(f"{b:02x}" for b in frame))


def scan_all(delay: float) -> None:
    import time

    for bank in (0x01, 0x02, 0x03):
        for bit in range(8):
            mask = 1 << bit
            send_bank(0x01, mask if bank == 0x01 else 0x00)
            send_bank(0x02, mask if bank == 0x02 else 0x00)
            send_bank(0x03, mask if bank == 0x03 else 0x00)
            print(f">>> ACTIVE: bank=0x{bank:02x} bit={bit} (mask=0x{mask:02x})")
            if delay <= 0:
                input("Press Enter for next bit...")
            else:
                time.sleep(delay)
    send_bank(0x01, 0x00)
    send_bank(0x02, 0x00)
    send_bank(0x03, 0x00)


def main() -> None:
    ap = argparse.ArgumentParser(description="Control Rigol front-panel LEDs via /dev/ttyS0 bitmask")
    ap.add_argument("leds", nargs="*", help="LED names to turn ON (e.g. ch1 run), or 'all_off'")
    ap.add_argument("--scan", action="store_true", help="Scan all 24 bits across banks 1..3")
    ap.add_argument("--delay", type=float, default=0.0, help="Auto-advance delay in seconds (0 = press Enter)")
    args = ap.parse_args()

    if args.scan:
        scan_all(args.delay)
        return

    if not args.leds or args.leds == ["all_off"]:
        send_bank(0x01, 0x00)
        send_bank(0x02, 0x00)
        send_bank(0x03, 0x00)
        return

    if args.leds == ["all_on"]:
        send_bank(0x01, sum(BANK0.values()))
        send_bank(0x02, sum(BANK1.values()))
        send_bank(0x03, sum(BANK2.values()))
        return

    m0 = m1 = m2 = None
    for name in args.leds:
        if name in BANK0:
            m0 = (m0 or 0) | BANK0[name]
        elif name in BANK1:
            m1 = (m1 or 0) | BANK1[name]
        elif name in BANK2:
            m2 = (m2 or 0) | BANK2[name]
        else:
            ap.error(f"Unknown LED: {name}")

    if m0 is not None:
        send_bank(0x01, m0)
    if m1 is not None:
        send_bank(0x02, m1)
    if m2 is not None:
        send_bank(0x03, m2)


if __name__ == "__main__":
    main()
