#!/bin/sh
# Usage: ./build-deb.sh   on Debian or Ubuntu; writes the package to dist/
# On another system: docker run --rm -v "$PWD":/w debian:12 /w/build-deb.sh
set -e
cd "$(dirname "$0")"
V=$(sed -n 's/^Version: //p' debian/control)
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
D=$T/usr/share/doc/miix-rotate
mkdir -p "$T/DEBIAN" "$T/usr/bin" "$T/usr/share/applications" "$T/usr/share/X11/xorg.conf.d" "$T/etc/xdg/autostart" "$D" dist
cp bin/miix-rotate "$T/usr/bin/"; cp 90-miix-rotate.conf "$T/usr/share/X11/xorg.conf.d/"
cp desktop/miix-rotate.desktop desktop/miix-rotate-auto.desktop "$T/usr/share/applications/"
cp desktop/miix-rotate-follow.desktop "$T/etc/xdg/autostart/"
cp README.md "$D/"; cp LICENSE "$D/copyright"; cp debian/control "$T/DEBIAN/"
echo /etc/xdg/autostart/miix-rotate-follow.desktop > "$T/DEBIAN/conffiles"
find "$T" -type d -exec chmod 755 {} +; find "$T" -type f -exec chmod 644 {} +
chmod 755 "$T/usr/bin/miix-rotate"
dpkg-deb --root-owner-group -b "$T" "dist/miix-rotate_${V}_all.deb"
