#!/usr/bin/env bash
# A monitoring server that asks a router (SNMP) and gets its messages (syslog), flows (NetFlow) and time questions (NTP).
#   pc 10.1.0.10 -- r1 -- 10.9.0.10 mon
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
need snmpd snmpd
need snmpget snmp
need rsyslogd rsyslog
need softflowd softflowd
need nfcapd nfdump
need chronyd chrony
node pc mon
router r1
cable pc eth0 r1 lan
cable r1 srv mon eth0
addr pc eth0 10.1.0.10/24
addr r1 lan 10.1.0.1/24
addr r1 srv 10.9.0.1/24
addr mon eth0 10.9.0.10/24
gateway pc 10.1.0.1
gateway mon 10.9.0.1
nameserver r1 10.9.0.10

# SNMP agent on r1: version 2c with the community "lab-read", version 3 with the user "monitor"
mkdir -p "$RUN/snmp"
cat > "$RUN/snmpd.conf" <<'CONF'
agentaddress udp:161
rocommunity lab-read 10.9.0.0/24
createUser monitor SHA-256 "auth-password" AES "priv-password"
rouser monitor authPriv
sysLocation cellar, rack 2
sysContact admin@corp.example
sysName r1
trap2sink 10.9.0.10 lab-read
CONF
systemd-run --quiet --collect --unit=netlab-snmpd --setenv=SNMP_PERSISTENT_DIR="$RUN/snmp" \
  ip netns exec r1 snmpd -f -Lo -C -c "$RUN/snmpd.conf"

# Syslog server on mon. Its /etc/rsyslog.conf comes from /etc/netns/mon, its messages go to /run/netlab/log.
mkdir -p "$RUN/log" /etc/netns/mon/chrony
cat > /etc/netns/mon/rsyslog.conf <<'CONF'
module(load="imudp")
input(type="imudp" port="514")
template(name="line" type="string" string="%timegenerated% %fromhost-ip% %syslogfacility-text%.%syslogseverity-text% %syslogtag% %msg%\n")
*.* action(type="omfile" file="/var/log/netlab/network.log" template="line")
CONF
systemd-run --quiet --collect --unit=netlab-rsyslog --property="BindPaths=$RUN/log:/var/log/netlab" \
  ip netns exec mon rsyslogd -n -i NONE

# Flows: r1 counts, mon collects
mkdir -p "$RUN/flows"
service mon nfcapd nfcapd -w "$RUN/flows" -p 2055 -t 10
service r1 softflowd softflowd -d -i lan -n 10.9.0.10:2055 -v 9 -t maxlife=20 -t expint=5 -c "$RUN/softflowd.ctl" -p "$RUN/softflowd.pid"

# Time server on mon
cat > /etc/netns/mon/chrony/chrony.conf <<'CONF'
local stratum 3
allow 10.0.0.0/8
cmdport 0
bindcmdaddress /
pidfile /run/chrony/netlab.pid
CONF
service mon chrony chronyd -d -x
web mon
head -c 3000000 /dev/zero > "$RUN/www/mon/big"
echo "Ready. Try: on mon snmpget -v 2c -c lab-read 10.9.0.1 1.3.6.1.2.1.1.5.0"
