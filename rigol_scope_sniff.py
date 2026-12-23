import argparse
import collections
import datetime
import json
import os
import re
import subprocess

DEVICE = "192.168.137.82:55555"
LOG_DIR = r"d:\Projects\rigol\logs"

SCOPE_RE = re.compile(r"\[([^\]]+\.(?:cpp|c|h))\]\[([^\]]+)\]\[(\d+)\]:(.*)$")


def summarize(lines, json_path):
    calls = collections.defaultdict(lambda: {"count": 0, "samples": []})
    for line in lines:
        m = SCOPE_RE.search(line)
        if not m:
            continue
        src, func, lno, msg = m.group(1), m.group(2), m.group(3), m.group(4).strip()
        key = f"{src}::{func}:{lno}"
        entry = calls[key]
        entry["count"] += 1
        if len(entry["samples"]) < 5 and msg not in entry["samples"]:
            entry["samples"].append(msg)

    ordered = dict(sorted(calls.items(), key=lambda kv: -kv[1]["count"]))
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(ordered, f, indent=2, ensure_ascii=False)

    print(f"\n=== [RIGOL.SCOPE] SUMMARY ({len(ordered)} unique call sites) ===")
    for key, info in list(ordered.items())[:25]:
        sample = info["samples"][0][:80] if info["samples"] else ""
        print(f"  {key:<48} x{info['count']:<5} | {sample}")
    print(f"Saved JSON -> {json_path}")


def main():
    ap = argparse.ArgumentParser(description="Sniff [RIGOL.SCOPE] native driver logs")
    ap.add_argument("--dump", action="store_true", help="Dump current buffer and exit")
    args = ap.parse_args()

    os.makedirs(LOG_DIR, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    raw_path = os.path.join(LOG_DIR, f"rigol_scope_{ts}.txt")
    json_path = os.path.join(LOG_DIR, f"rigol_scope_api_{ts}.json")

    if args.dump:
        res = subprocess.run(
            ["adb", "-s", DEVICE, "logcat", "-d", "-s", "[RIGOL.SCOPE]"],
            capture_output=True,
            text=True,
            errors="replace",
            check=False,
        )
        lines = res.stdout.splitlines()
        with open(raw_path, "w", encoding="utf-8") as f:
            f.write(res.stdout)
        print(f"Saved {len(lines)} lines -> {raw_path}")
        summarize(lines, json_path)
        return

    print(f"Sniffing [RIGOL.SCOPE] -> {raw_path} (Ctrl+C to stop & summarize)...", flush=True)
    p = subprocess.Popen(
        ["adb", "-s", DEVICE, "logcat", "-s", "[RIGOL.SCOPE]"],
        stdout=subprocess.PIPE,
        text=True,
        errors="replace",
    )
    lines = []
    try:
        with open(raw_path, "w", encoding="utf-8") as f:
            for line in p.stdout:
                f.write(line)
                lines.append(line)
                m = SCOPE_RE.search(line)
                if m:
                    print(f"[{m.group(1)}::{m.group(2)}] {m.group(4).strip()}", flush=True)
    except KeyboardInterrupt:
        p.terminate()
    summarize(lines, json_path)


if __name__ == "__main__":
    main()
