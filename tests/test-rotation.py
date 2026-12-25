#!/usr/bin/env python3
# Usage: sudo DISPLAY=:0 XAUTHORITY=$HOME/.Xauthority python3 test-rotation.py   on the tablet, with "miix-rotate follow" running
# Adds and removes a simulated touch panel. Do not touch the screen meanwhile, and log out and in afterwards if taps are ignored.
# Turns the screen four ways, taps one panel spot with a simulated touch panel and compares where the desktop sees it.
import ctypes as C, fcntl, os, re, struct, subprocess, time

W, H, U, V = 800, 1280, 200, 320    # panel size and tapped spot
EXPECT = {'normal': (200, 320), 'left': (960, 200), 'inverted': (600, 960), 'right': (320, 600)}

class Attributes(C.Structure):
    _fields_ = [('a', C.c_ulong * 4), ('b', C.c_int * 3), ('planes', C.c_ulong), ('pixel', C.c_ulong), ('save', C.c_int),
                ('event_mask', C.c_long), ('no_propagate', C.c_long), ('override', C.c_int), ('map', C.c_ulong), ('cursor', C.c_ulong)]
x = C.CDLL('libX11.so.6')
x.XOpenDisplay.restype = C.c_void_p
x.XDefaultRootWindow.restype = C.c_ulong
x.XDefaultRootWindow.argtypes = [C.c_void_p]
x.XCreateWindow.restype = C.c_ulong
x.XCreateWindow.argtypes = [C.c_void_p, C.c_ulong] + [C.c_int] * 2 + [C.c_uint] * 3 + [C.c_int, C.c_uint, C.c_void_p, C.c_ulong, C.POINTER(Attributes)]
for f in ('XMapRaised', 'XDestroyWindow'):
    getattr(x, f).argtypes = [C.c_void_p, C.c_ulong]
x.XSync.argtypes = [C.c_void_p, C.c_int]
x.XPending.argtypes = [C.c_void_p]
x.XNextEvent.argtypes = [C.c_void_p, C.c_void_p]
d = x.XOpenDisplay(None)
assert d, 'no desktop'

def tap(ui):
    def send(*events):
        for t, c, v in events + ((0, 0, 0),):
            os.write(ui, struct.pack('llHHi', 0, 0, t, c, v))
    send((3, 47, 0), (3, 57, 1), (3, 53, U), (3, 54, V), (1, 330, 1), (3, 0, U), (3, 1, V)); time.sleep(.08)
    send((3, 57, -1), (1, 330, 0))

def seen(ui):
    """Desktop position of a tap, caught by an invisible window over everything."""
    a = Attributes(); a.override, a.event_mask = 1, 4 | 8
    w = x.XCreateWindow(d, x.XDefaultRootWindow(d), 0, 0, 1280, 1280, 0, 0, 2, None, 1 << 9 | 1 << 11, C.byref(a))
    x.XMapRaised(d, w); x.XSync(d, 0); time.sleep(.2)
    tap(ui); time.sleep(.3)
    spot, e = None, C.create_string_buffer(192)
    while x.XPending(d):
        x.XNextEvent(d, e)
        if struct.unpack_from('i', e)[0] == 4:
            spot = struct.unpack_from('ii', e, 72)
    x.XDestroyWindow(d, w); x.XSync(d, 0)
    return spot

def rotation():
    out = subprocess.run(['xrandr', '--query'], capture_output=True, text=True).stdout
    m = re.search(r'^DSI-1 connected.*?\d+x\d+\+\d+\+\d+ (?:(left|right|inverted) )?\(', out, re.M)
    return m and (m.group(1) or 'normal')

before = rotation()
ui = os.open('/dev/uinput', os.O_WRONLY | os.O_NONBLOCK)
for request, value in ((0x40045564, 1), (0x40045564, 3), (0x40045565, 330), (0x4004556e, 1)):
    fcntl.ioctl(ui, request, value)
for code, top in ((0, W), (1, H), (47, 1), (53, W), (54, H), (57, 65535)):
    fcntl.ioctl(ui, 0x40045567, code)
    fcntl.ioctl(ui, 0x401c5504, struct.pack('HH6i', code, 0, 0, 0, top, 0, 0, 0))
fcntl.ioctl(ui, 0x405c5503, struct.pack('4H80sI', 3, 0x2808, 0x1015, 1, b'FTSC1000 simulated', 0))
fcntl.ioctl(ui, 0x5501); time.sleep(1.5)
bad = 0
def check(label, direction):
    global bad
    spot = seen(ui); want = EXPECT[direction]
    ok = spot is not None and max(abs(spot[0] - want[0]), abs(spot[1] - want[1])) <= 3
    bad += not ok
    print(f'{label}: screen {rotation()}, tap at {spot}, expected {want}: {"ok" if ok else "WRONG"}', flush=True)
try:
    check('new touch device', before)
    for r in ('normal', 'left', 'inverted', 'right'):
        subprocess.run(['xrandr', '--output', 'DSI-1', '--rotate', r], check=True); time.sleep(1.2)
        check('plain xrandr', r)
    for r in ('inverted', 'left', 'normal', 'right'):
        subprocess.run(['miix-rotate', 'next'], check=True, stdout=subprocess.DEVNULL); time.sleep(1)
        check('miix-rotate next', r)
finally:
    subprocess.run(['xrandr', '--output', 'DSI-1', '--rotate', before])
    fcntl.ioctl(ui, 0x5502)
print('wrong:', bad)
raise SystemExit(bool(bad))
