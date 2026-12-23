import socket
import time

HOST = "192.168.137.82"
PORT = 5555


def scpi(sock, cmd):
    sock.sendall((cmd + "\n").encode("ascii"))
    print(f"-> {cmd}")


def main():
    with socket.create_connection((HOST, PORT), timeout=3) as s:
        s.sendall(b"*IDN?\n")
        print("IDN:", s.recv(1024).decode("ascii", errors="replace").strip())

        for ch in (1, 2, 3, 4):
            scpi(s, f":CHANnel{ch}:DISPlay ON")
            time.sleep(0.35)

        scpi(s, ":RUN")
        time.sleep(0.6)
        scpi(s, ":STOP")
        time.sleep(0.6)
        scpi(s, ":SINGle")
        time.sleep(0.6)
        scpi(s, ":RUN")
        print("LED test sequence done.")


if __name__ == "__main__":
    main()
