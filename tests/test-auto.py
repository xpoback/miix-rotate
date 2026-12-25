#!/usr/bin/env python3
# Usage: DISPLAY=:0 python3 test-auto.py   on the tablet; plays a simulated motion sensor to its own copy of "miix-rotate follow"
# Stop the running one first: pkill -f "^[^ ]*python3 /usr/bin/miix-rotate follow"
import os, re, subprocess, sys, tempfile, time
from gi.repository import Gio, GLib

NAME, PATH = 'net.hadess.SensorProxy', '/net/hadess/SensorProxy'
if len(sys.argv) == 3 and sys.argv[1] == 'sensor':
    # Simulated service: takes its direction from the file named in the second argument.
    xml = f'''<node><interface name="{NAME}"><method name="ClaimAccelerometer"/>
<property name="HasAccelerometer" type="b" access="read"/><property name="AccelerometerOrientation" type="s" access="read"/></interface></node>'''
    now = lambda: open(sys.argv[2]).read().strip()
    bus = Gio.DBusConnection.new_for_address_sync(os.environ['DBUS_SYSTEM_BUS_ADDRESS'],
        Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)
    get = lambda c, s, p, i, prop: GLib.Variant('b', True) if prop == 'HasAccelerometer' else GLib.Variant('s', now())
    bus.register_object(PATH, Gio.DBusNodeInfo.new_for_xml(xml).interfaces[0], lambda *a: a[-1].return_value(None), get, None)
    Gio.bus_own_name_on_connection(bus, NAME, 0, None, None)
    last = [now()]
    def poll():
        if now() != last[0]:
            last[0] = now()
            bus.emit_signal(None, PATH, 'org.freedesktop.DBus.Properties', 'PropertiesChanged',
                            GLib.Variant('(sa{sv}as)', (NAME, {'AccelerometerOrientation': GLib.Variant('s', last[0])}, [])))
        return True
    GLib.timeout_add(30, poll)
    GLib.MainLoop().run()

def rotation():
    out = subprocess.run(['xrandr', '--query'], capture_output=True, text=True).stdout
    m = re.search(r'^DSI-1 connected.*?\d+x\d+\+\d+\+\d+ (?:(left|right|inverted) )?\(', out, re.M)
    return m and (m.group(1) or 'normal')

tmp = tempfile.mkdtemp(); state = tmp + '/direction'; program = os.environ.get('MIIX_ROTATE', '/usr/bin/miix-rotate')
def hold(direction, wait=1.5):
    with open(state + '.new', 'w') as f: f.write(direction)
    os.replace(state + '.new', state); time.sleep(wait)
before, bad = rotation(), 0
def check(label, want):
    global bad
    got = rotation(); bad += got != want
    print(f'{label}: {got}, expected {want}: {"ok" if got == want else "WRONG"}', flush=True)
hold('right-up', 0)
daemon = subprocess.Popen(['dbus-daemon', '--session', '--nofork', '--print-address=1'], stdout=subprocess.PIPE, text=True)
env = dict(os.environ, DBUS_SYSTEM_BUS_ADDRESS=daemon.stdout.readline().strip(), XDG_CONFIG_HOME=tmp)
start = lambda: subprocess.Popen([sys.executable, __file__, 'sensor', state], env=env)
sensor = start(); time.sleep(.7)
follower = subprocess.Popen([program, 'follow'], env=env)
run = lambda *a: subprocess.run([program, *a], env=env, stdout=subprocess.DEVNULL)
try:
    time.sleep(2)
    if sensor.poll() is not None:
        sys.exit('the simulated sensor did not start')
    check('start', 'right')
    for side, want in (('normal', 'normal'), ('left-up', 'left'), ('bottom-up', 'inverted'), ('right-up', 'right')):
        hold(side); check(side, want)
    hold('undefined'); check('lying flat', 'right')
    hold('left-up', .2); hold('right-up'); check('short wobble', 'right')
    run('left'); time.sleep(1); check('turned by hand', 'left')
    hold('bottom-up'); check('tablet turned after that', 'inverted')
    run('auto', 'off'); hold('right-up'); check('automatic off', 'inverted')
    run('auto', 'on'); time.sleep(1.5); check('automatic on again', 'right')
    sensor.kill(); sensor.wait(); time.sleep(.5); check('sensor service gone', 'right')
    hold('left-up', 0); sensor = start(); time.sleep(2.5); check('sensor service back', 'left')
    bad += follower.poll() is not None
finally:
    for p in (follower, sensor, daemon): p.kill(); p.wait()
    subprocess.run(['xrandr', '--output', 'DSI-1', '--rotate', before])
print('wrong:', bad)
raise SystemExit(bool(bad))
