> [!WARNING]
> this is something i had Claude make, none of it is written by me

# atom-xbox

Use a **Turtle Beach Atom** controller (iOS model) on Linux as an Xbox 360 pad.

Out of the box, Linux reads this controller wrong: the right stick lands on the trigger axes, some buttons show up as keyboard keys, and the analog triggers produce no usable axis. This script reads the raw HID reports and creates a virtual Xbox 360 pad from them.

## Features

- All buttons, D-pad and stick clicks mapped to the Xbox layout
- Analog triggers (0–1023)
- Y axis flipped to the Linux convention
- Adjustable stick and trigger dead zones
- Hides the original device to avoid double inputs
- Reconnects when the controller comes back

## Tested with

The iOS model of the Atom on Arch-based Linux, over Bluetooth. The Android model is untested.

## Requirements

```bash
sudo pacman -S --needed python python-evdev
```

## Try it

Pair the controller (it shows up as `Turtle Beach Atom`), then run:

```bash
sudo python atom_xbox.py
```

If you have another remapper (such as Input Remapper) using the controller, stop it first.

## Start at boot

From the repo folder:

```bash
sudo install -Dm755 atom_xbox.py /usr/local/bin/atom_xbox.py
sudo tee /etc/systemd/system/atom-xbox.service >/dev/null <<'EOF'
[Unit]
Description=Turtle Beach Atom as Xbox 360 pad

[Service]
ExecStartPre=/usr/bin/modprobe uinput
ExecStart=/usr/bin/python3 /usr/local/bin/atom_xbox.py
Restart=always

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now atom-xbox
```

Check on it with `systemctl status atom-xbox` or `journalctl -u atom-xbox`.

## Settings

Edit these at the top of `atom_xbox.py`, then reinstall and run `sudo systemctl restart atom-xbox`.

| Setting | Default | Meaning |
|---|---|---|
| `STICK_DEADZONE` | `0.15` | Fraction of stick travel ignored around the center |
| `TRIGGER_DEADZONE` | `40` | Trigger values (out of 1023) treated as zero |

## Uninstall

```bash
sudo systemctl disable --now atom-xbox
sudo rm /etc/systemd/system/atom-xbox.service /usr/local/bin/atom_xbox.py
sudo systemctl daemon-reload
```

## Report format

Worked out from captures of one controller. Each report is 14 bytes, little-endian. Byte numbers start at 0.

| Bytes | Contents |
|---|---|
| 0 | `01` up, `02` right, `04` down, `08` left, `10` A, `20` B, `40` X, `80` Y |
| 1 | `01` LB, `02` RB, `04` L3, `08` R3, `10` Guide, `20` View, `40` Menu |
| 2–5 | Left stick X, Y (signed 16-bit, up is positive) |
| 6–9 | Right stick X, Y (signed 16-bit, up is positive) |
| 10–11 | Left trigger (0–1023) |
| 12–13 | Right trigger (0–1023) |

## Disclaimer

Unofficial project, not affiliated with Turtle Beach or Microsoft.
