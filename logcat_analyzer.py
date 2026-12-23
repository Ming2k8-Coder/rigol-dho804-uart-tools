import argparse
import collections
import datetime
import os
import re
import subprocess
import sys

DEVICE = "192.168.137.82:55555"
LOG_DIR = r"d:\Projects\rigol\logs"
PANEL_KEY_SMALI = r"d:\Projects\rigol\PanelKeyCode.smali"

LINE_RE = re.compile(
    r"^([VDIWEF])/([^\(]+?)\(\s*\d+\):\s*(.*)$"
)
UART_RE = re.compile(r"UART READ C ([0-9a-fA-F]+)")
SMALI_KEY_RE = re.compile(r"\.field public static final ([A-Z0-9_]+):I = 0x([0-9a-fA-F]+)")

ENCODER_NAMES = {
    0x80: "KNOB_HORIZONTAL_POS",
    0x90: "KNOB_VERTICAL_POS",
    0xA0: "KNOB_FUNC2",
    0xB0: "KNOB_FUNC1",
    0xC0: "KNOB_HORIZONTAL_SCALE",
    0xD0: "KNOB_VERTICAL_LEVEL",
    0xE0: "KNOB_TRIG",
}

KEY_OVERRIDES = {
    0x04: "KEY_NAVIGATE",
    0x05: "KEY_MENU",
    0x06: "KEY_RECORD_BACK",
    0x08: "KEY_RECORD_FORWARD",
}


def load_panel_keys():
    keys = {}
    if not os.path.exists(PANEL_KEY_SMALI):
        return keys
    with open(PANEL_KEY_SMALI, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = SMALI_KEY_RE.search(line)
            if m:
                name, code = m.group(1), int(m.group(2), 16)
                keys[code] = name
    keys.update(KEY_OVERRIDES)
    return keys


def analyze_lines(lines):
    levels = collections.Counter()
    tags = collections.Counter()
    errors = []
    uart_frames = collections.Counter()
    uart_buf = []

    for line in lines:
        m = LINE_RE.match(line.strip())
        if not m:
            continue
        lvl, tag, msg = m.group(1), m.group(2).strip(), m.group(3)
        levels[lvl] += 1
        tags[(lvl, tag)] += 1

        if lvl in ("E", "F") and tag != "WATCHDOG":
            errors.append(f"[{lvl}/{tag}] {msg}")

        if tag == "WATCHDOG":
            um = UART_RE.search(msg)
            if um:
                b = int(um.group(1), 16)
                if not uart_buf and b != 0xFA:
                    continue
                uart_buf.append(b)
                if len(uart_buf) == 5:
                    if uart_buf[4] == 0xAF:
                        frame = " ".join(f"{x:02x}" for x in uart_buf)
                        uart_frames[frame] += 1
                    uart_buf.clear()

    print("\n=== LOGCAT SUMMARY ===")
    print("Levels:", dict(levels))

    print("\nTop 15 (Level, Tag):")
    for (lvl, tag), cnt in tags.most_common(15):
        print(f"  {lvl}/{tag:<28} {cnt}")

    panel_keys = load_panel_keys()
    print(f"\nNon-heartbeat UART frames ({len(uart_frames)} unique):")
    for frame, cnt in uart_frames.most_common(20):
        parts = frame.split()
        cmd_byte = int(parts[1], 16)
        val_byte = int(parts[2], 16)
        if (val_byte & 0x0F) in (0x0A, 0x0B) and 0x30 <= cmd_byte <= 0x4F:
            direction = "CW" if (val_byte & 0x0F) == 0x0A else "CCW"
            knob = ENCODER_NAMES.get(val_byte & 0xF0, f"ENCODER_0x{cmd_byte:02x}")
            label = f"{knob}_{direction}"
            state = f"0x{val_byte:02x}"
        elif val_byte == 0:
            label = f"SCAN_0x{cmd_byte:02x}"
            state = "RELEASE"
        else:
            label = panel_keys.get(val_byte, f"KEY_0x{val_byte:02x}")
            state = f"PRESS(scan=0x{cmd_byte:02x})"
        print(f"  {frame}  [{label:<20} {state:<18}]  (x{cnt})")

    print(f"\nErrors/Fatal (excluding WATCHDOG, showing last 20 of {len(errors)}):")
    for e in errors[-20:]:
        print(" ", e[:160])


def main():
    ap = argparse.ArgumentParser(description="Rigol DHO804 logcat logger & analyzer")
    ap.add_argument("--dump", action="store_true", help="Dump current logcat buffer and analyze")
    args = ap.parse_args()

    os.makedirs(LOG_DIR, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_file = os.path.join(LOG_DIR, f"logcat_{ts}.txt")

    if args.dump:
        res = subprocess.run(
            ["adb", "-s", DEVICE, "logcat", "-d", "-v", "brief"],
            capture_output=True,
            text=True,
            errors="replace",
            check=False,
        )
        with open(out_file, "w", encoding="utf-8") as f:
            f.write(res.stdout)
        print(f"Saved {len(res.stdout.splitlines())} lines -> {out_file}")
        analyze_lines(res.stdout.splitlines())
        return

    print(f"Streaming logcat -> {out_file} (Ctrl+C to stop & summarize)...", flush=True)
    panel_keys = load_panel_keys()
    p = subprocess.Popen(
        ["adb", "-s", DEVICE, "logcat", "-v", "brief"],
        stdout=subprocess.PIPE,
        text=True,
        errors="replace",
    )
    lines = []
    uart_buf = []
    try:
        with open(out_file, "w", encoding="utf-8") as f:
            for line in p.stdout:
                f.write(line)
                lines.append(line)
                if "WATCHDOG" in line:
                    um = UART_RE.search(line)
                    if um:
                        b = int(um.group(1), 16)
                        if not uart_buf and b != 0xFA:
                            continue
                        uart_buf.append(b)
                        if len(uart_buf) == 5:
                            if uart_buf[4] == 0xAF:
                                cmd_b, val_b = uart_buf[1], uart_buf[2]
                                if (val_b & 0x0F) in (0x0A, 0x0B) and 0x30 <= cmd_b <= 0x4F:
                                    d = "CW" if (val_b & 0x0F) == 0x0A else "CCW"
                                    knob = ENCODER_NAMES.get(val_b & 0xF0, f"ENCODER_0x{cmd_b:02x}")
                                    lbl, st = f"{knob}_{d}", f"0x{val_b:02x}"
                                elif val_b == 0:
                                    lbl, st = f"SCAN_0x{cmd_b:02x}", "RELEASE"
                                else:
                                    lbl, st = panel_keys.get(val_b, f"KEY_0x{val_b:02x}"), f"PRESS(scan=0x{cmd_b:02x})"
                                frame = " ".join(f"{x:02x}" for x in uart_buf)
                                print(f"{frame}  [{lbl:<20} {st}]", flush=True)
                            uart_buf.clear()
    except KeyboardInterrupt:
        p.terminate()
    analyze_lines(lines)


if __name__ == "__main__":
    main()
