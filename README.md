# em06-pollrate-unlocker

Set the polling rate of the ProtoArc EM06 mouse to 125, 250, 500 or 1000 Hz over its 2.4 GHz receiver. The mouse ships at 125 Hz.

## Requirements

- ProtoArc EM06 with its USB receiver (USB ID `260d:1254`)
- The mouse switched to **2.4 GHz mode**. Bluetooth is limited to about 125 Hz, and the command only reaches the mouse through the receiver.
- Python 3 with `hidapi`

```sh
pip install -r requirements.txt
```

macOS: grant your terminal Input Monitoring access (System Settings > Privacy & Security > Input Monitoring), then restart the terminal.
Linux: run with `sudo` or add a udev rule for `260d:1254`.

## Usage

```sh
python3 em06.py get          # show current rate
python3 em06.py set 1000     # set rate: 125, 250, 500 or 1000
```

Move the mouse once before running so it is awake. The mouse confirms each change. The setting persists until changed.

## Verifying the rate

Browser polling-rate testers on macOS are capped near the display refresh rate (for example, about 165 Hz on a 165 Hz monitor) and cannot show 1000 Hz. On macOS, measure at the system level instead:

```sh
swiftc -O tools/rate.swift -o rate
./rate          # move the mouse continuously while it runs
```

On Windows, browser testers report the real rate.

## Protocol

Output report `8` on the receiver's vendor interface (usage page `0xFF02`), 16 bytes:

```
07 00 00 00 02 VV (55-VV) 00 ... 00 CS
```

- `07` write, `08` read; bytes 1-3 address (`0` = polling rate); byte 4 length
- `VV`: `08` = 125 Hz, `04` = 250 Hz, `02` = 500 Hz, `01` = 1000 Hz
- `CS = (0x55 - 0x08 - sum(bytes 0..14)) & 0xFF`

The receiver echoes the command on report `8` when the mouse acknowledges it.

## Disclaimer

Unofficial and not affiliated with ProtoArc. Use at your own risk. Higher polling rates reduce battery life.
