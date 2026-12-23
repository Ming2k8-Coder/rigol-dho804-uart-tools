import argparse
import socket

HOST = "192.168.137.82"
PORT = 5555


def send_scpi(cmd: str) -> None:
    with socket.create_connection((HOST, PORT), timeout=3) as s:
        s.sendall((cmd + "\n").encode("ascii"))
    print(f"OK: {cmd}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Control Rigol front-panel LEDs via SCPI")
    ap.add_argument(
        "target",
        choices=["ch1", "ch2", "ch3", "ch4", "run", "stop", "single"],
        help="LED / state target",
    )
    ap.add_argument(
        "state",
        nargs="?",
        choices=["on", "off"],
        default="on",
        help="State for ch1..ch4 (default: on)",
    )
    args = ap.parse_args()

    if args.target.startswith("ch"):
        ch = args.target[2:]
        send_scpi(f":CHANnel{ch}:DISPlay {args.state.upper()}")
    elif args.target == "run":
        send_scpi(":RUN")
    elif args.target == "stop":
        send_scpi(":STOP")
    elif args.target == "single":
        send_scpi(":SINGle")


if __name__ == "__main__":
    main()
