#!/usr/bin/env python3
"""Read or set the polling rate of a ProtoArc EM06 through its 2.4 GHz receiver."""

import argparse
import sys
import time

import hid

VENDOR_ID = 0x260D
PRODUCT_ID = 0x1254
CONFIG_USAGE_PAGE = 0xFF02
REPORT_ID = 8

CMD_WRITE = 0x07
CMD_READ = 0x08
ADDR_POLL_RATE = (0x00, 0x00, 0x00)

RATE_TO_VALUE = {125: 8, 250: 4, 500: 2, 1000: 1}
VALUE_TO_RATE = {v: k for k, v in RATE_TO_VALUE.items()}


def build_frame(cmd, data=b""):
    frame = bytearray(16)
    frame[0] = cmd
    frame[1:4] = bytes(ADDR_POLL_RATE)
    frame[4] = 2
    frame[5:5 + len(data)] = data
    frame[15] = (0x55 - REPORT_ID - sum(frame[:15])) & 0xFF
    return bytes(frame)


def open_receiver():
    if sys.platform == "darwin":
        # The system holds the mouse; hidapi must open devices non-exclusively.
        import ctypes
        ctypes.CDLL(hid.__file__).hid_darwin_set_open_exclusive(0)

    devices = hid.enumerate(VENDOR_ID, PRODUCT_ID)
    if not devices:
        sys.exit("Receiver not found (USB 260d:1254). Is the dongle plugged in?")
    config = [d for d in devices if d["usage_page"] == CONFIG_USAGE_PAGE]
    if not config:  # Linux hidraw does not report usage pages
        config = [d for d in devices if d["interface_number"] == 1]
    if not config:
        sys.exit("Receiver found, but not its configuration interface.")

    dev = hid.device()
    try:
        dev.open_path(config[0]["path"])
    except OSError:
        hint = ""
        if sys.platform == "darwin":
            hint = " Grant your terminal Input Monitoring access in System Settings."
        elif sys.platform.startswith("linux"):
            hint = " Run with sudo or add a udev rule for 260d:1254."
        sys.exit("Could not open the receiver." + hint)
    dev.set_nonblocking(True)
    return dev


def transact(dev, cmd, data=b"", timeout=1.0):
    while dev.read(64):
        pass
    dev.write(bytes([REPORT_ID]) + build_frame(cmd, data))
    deadline = time.time() + timeout
    while time.time() < deadline:
        reply = dev.read(64)
        # Replies on report 8 echo the command: [8, cmd, addr0..2, len, value, 0x55-value, ...]
        if reply and len(reply) >= 8 and reply[0] == REPORT_ID and reply[1] == cmd:
            return reply
        time.sleep(0.002)
    return None


def no_reply():
    sys.exit("No reply from the mouse. Make sure it is switched to 2.4 GHz mode "
             "(not Bluetooth) and move it to wake it, then retry.")


def get_rate(dev):
    reply = transact(dev, CMD_READ)
    if reply is None:
        no_reply()
    value, check = reply[6], reply[7]
    if (value + check) & 0xFF != 0x55 or value not in VALUE_TO_RATE:
        sys.exit("Unexpected reply: " + bytes(reply).hex(" "))
    return VALUE_TO_RATE[value]


def set_rate(dev, rate):
    value = RATE_TO_VALUE[rate]
    reply = transact(dev, CMD_WRITE, bytes([value, 0x55 - value]))
    if reply is None:
        no_reply()
    if reply[6] != value:
        sys.exit("Mouse did not accept the setting: " + bytes(reply).hex(" "))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("get", help="show the current polling rate")
    p_set = sub.add_parser("set", help="set the polling rate")
    p_set.add_argument("rate", type=int, choices=sorted(RATE_TO_VALUE), help="rate in Hz")
    args = parser.parse_args()

    dev = open_receiver()
    try:
        if args.command == "set":
            set_rate(dev, args.rate)
        print(f"{get_rate(dev)} Hz")
    finally:
        dev.close()


if __name__ == "__main__":
    main()
