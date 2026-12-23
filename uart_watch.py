import re
import subprocess
import sys

cmd = ["adb", "-s", "192.168.137.82:55555", "logcat", "-s", "WATCHDOG"]
subprocess.run(["adb", "-s", "192.168.137.82:55555", "logcat", "-c"], check=False)
p = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True, errors="replace")

buf = []
pat = re.compile(r"UART READ C ([0-9a-fA-F]+)")

print("Listening for Rigol front-panel UART frames (ignoring 0x08 heartbeat)...", flush=True)
try:
    for line in p.stdout:
        m = pat.search(line)
        if not m:
            continue
        b = int(m.group(1), 16)
        if not buf and b != 0xFA:
            continue
        buf.append(b)
        if len(buf) == 5:
            if buf[4] == 0xAF and buf[1] != 0x08:
                print(" ".join(f"{x:02x}" for x in buf), flush=True)
            buf.clear()
except KeyboardInterrupt:
    p.terminate()
    sys.exit(0)
