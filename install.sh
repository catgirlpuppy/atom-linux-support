#!/usr/bin/env bash
# Install atom_xbox.py as a service that starts at boot.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

if [[ $EUID -ne 0 ]]; then
    exec sudo bash "$PWD/install.sh"
fi

pacman -S --needed python python-evdev bluez bluez-utils
systemctl enable --now bluetooth
install -Dm755 atom_xbox.py /usr/local/bin/atom_xbox.py

cat > /etc/systemd/system/atom-xbox.service << 'UNIT'
[Unit]
Description=Turtle Beach Atom as Xbox 360 pad

[Service]
ExecStartPre=/usr/bin/modprobe uinput
ExecStart=/usr/bin/python3 /usr/local/bin/atom_xbox.py
Restart=always

[Install]
WantedBy=multi-user.target
UNIT

systemctl daemon-reload
systemctl enable atom-xbox
systemctl restart atom-xbox
echo "Installed. Now pair the Atom with bluetoothctl (scan on, pair, trust, connect)."
