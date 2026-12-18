#!/bin/bash
set -e
if [ "$EUID" -eq 0 ]; then
  echo "Please run this installer as your normal user, not with sudo."
  exit 1
fi
sudo apt update
sudo apt install -y python3-gi gir1.2-gtk-3.0 gir1.2-ayatanaappindicator3-0.1 gir1.2-notify-0.7 curl iputils-ping
sudo install -m 755 nexora-online.py /usr/local/bin/nexora-online
mkdir -p "$HOME/.config/autostart"
install -m 644 nexora-online.desktop "$HOME/.config/autostart/nexora-online.desktop"
echo "Installed Nexora Online. Log out and back in, or run: nexora-online"
