# miix-rotate: screen, touch and automatic rotation for the Lenovo Miix 300 on Linux

Screen rotation with a matching touchscreen for the Lenovo Miix 300-10IBY tablet (type 80NR, Intel Atom Z3735F), on Debian 12 with an X11 desktop (tested with LXQt 1.2 and xfwm4 on 2026-12-25).

**Not required with GNOME on Wayland.** GNOME rotates screen and touch by itself while the keyboard is detached, with the package `iio-sensor-proxy`. This program is intended for LXQt and other X11 desktops.

## Symptoms without this program

- After `xrandr --rotate`, the touchscreen axes are wrong and taps land in the wrong place.
- The screen does not rotate when the tablet is turned.
- After the keyboard was detached, the LXQt panel and the desktop icons ignore taps.

## Features

- The screen rotates automatically when the tablet is turned.
- The touch panel follows every rotation, also one made with `xrandr` or a settings program.
- Picture and touch are already turned on the login screen.
- When the panel and the desktop icons ignore taps after the keyboard lost contact, they are restarted automatically (LXQt only).

## Installation

Copy this folder to the tablet, open a terminal in it and run:

```bash
./build-deb.sh
```

```bash
sudo apt install ./dist/miix-rotate_1.1_all.deb
```

Log out and in again, then check:

```bash
miix-rotate
```

The output should show the direction of screen and touch and `automatic rotation: on`.

## Usage

| Command | Effect |
|---|---|
| `miix-rotate right`, `left`, `normal`, `inverted` | Turns screen and touch. `normal` is upright, `right` is with the keyboard attached |
| `miix-rotate next` | A quarter turn, also "Rotate Screen" in the start menu |
| `miix-rotate auto on`, `off`, `toggle` | Automatic rotation, also "Automatic Rotation On/Off" in the start menu |
| `miix-rotate repair` | Restarts the panel and the desktop icons |
| `miix-rotate follow` | Background part, starts 4 seconds after login |

A direction chosen by hand stays until the tablet is turned the next time.

## Troubleshooting

| Symptom | Solution |
|---|---|
| The screen does not turn | `miix-rotate auto on`, then `pgrep -af "miix-rotate follow"` has to show a process. Turn the tablet while `monitor-sensor` runs: it has to print new directions |
| Taps land in the wrong place | Same process check. `miix-rotate` sets touch once by hand |
| The cursor moves but taps do nothing | `miix-rotate repair`, or log out and in |
| Log of the background part | `journalctl -t miix-rotate` |
| No desktop after a change of `90-miix-rotate.conf` | Delete `/usr/share/X11/xorg.conf.d/90-miix-rotate.conf` on a text console (Ctrl+Alt+F2) |

Removal: `sudo apt remove miix-rotate`.

## How it works

| Part | Task |
|---|---|
| `bin/miix-rotate` | One Python file. Talks to X11 through `libX11`, `libXi` and `libXrandr`, to the motion sensor through `iio-sensor-proxy`, and calls `xrandr` for turning |
| `90-miix-rotate.conf` | Screen and touch direction from the start of X11 on |
| `desktop/` | Menu entries and the startup entry |
| `tests/` | `test-auto.py` plays a simulated motion sensor, `test-rotation.py` a simulated touch panel |

- `xrandr` turns the picture only. The touch panel needs the X11 property `Coordinate Transformation Matrix`, which `follow` sets after every screen change.
- `follow` waits for 0.6 seconds without movement before it turns the screen.
- Automatic rotation is off while the file `~/.config/miix-rotate/auto-off` exists.
- Qt 5 programs that are already running ignore all taps after an input device came or went while a finger was on them. The Miix keyboard is a USB device and its contact drops out easily. `follow` counts the fingers on the screen, notices such a moment and restarts panel and icons through LXQt's session manager. The icons share a process with the folder windows, so they wait until those are closed.

## Other tablets

At the top of `bin/miix-rotate`, set `OUTPUT` to the screen's name from `xrandr` and `TOUCH` to the beginning of the touch panel's name from `/proc/bus/input/devices`. Use the same names in `90-miix-rotate.conf`.

## Related projects

- [lenovo-miix-300-linux](https://github.com/xpoback/lenovo-miix-300-linux): the guide, what works and what does not
- [miix-cameras](https://github.com/xpoback/miix-cameras): drivers for both cameras
- [miix-wifi](https://github.com/xpoback/miix-wifi): keeps the Wi-Fi connected

## License

MIT, see `LICENSE`.
