#!/usr/bin/env bash
set -uo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
systemctl disable --now --quiet lab-shop 2>/dev/null
systemctl stop lab-metrics lab-legacy 2>/dev/null
umount /srv/lab-shop; rmdir /srv/lab-shop
rm -rf /opt/lab-shop /etc/lab-shop /etc/systemd/system/lab-shop.service /var/lib/lab-shop.img
sed -i '/shop.lab.internal/d' /etc/hosts
userdel labshop 2>/dev/null
systemctl daemon-reload
echo "Removed the lab shop"
