#!/usr/bin/env bash
# A real Wi-Fi network with simulated radios: one access point and one laptop.
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need hostapd hostapd
need wpa_supplicant wpasupplicant
need iw iw
modprobe mac80211_hwsim radios=2
node ap laptop
sleep 1
i=0
for phy in $(ls /sys/class/ieee80211); do
  dev=$(ls "/sys/class/ieee80211/$phy/device/net" | head -1)
  i=$((i + 1))
  [ "$i" = 1 ] && n=ap || n=laptop
  iw phy "$phy" set netns name "$n"
  ip -n "$n" link set "$dev" name wlan0
done
cp "$(dirname "$0")/hostapd.conf" "$(dirname "$0")/laptop.conf" "$RUN/"
addr ap wlan0 10.8.0.1/24
service ap hostapd hostapd "$RUN/hostapd.conf"
sleep 2
service laptop wpa wpa_supplicant -i wlan0 -c "$RUN/laptop.conf"
addr laptop wlan0 10.8.0.2/24
echo "Ready. Wait 10 seconds, then try: sudo ip netns exec laptop iw dev wlan0 link"
