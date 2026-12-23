#!/usr/bin/env bash
set -uo pipefail
. "$(dirname "$0")/../lib.sh"
modprobe -r mac80211_hwsim 2>/dev/null
stop_lab
