#!/usr/bin/env bash
# Two offices connected by IPsec (strongSwan, IKEv2), and one OpenVPN client.
#   pc1 10.1.0.10 -- 10.1.0.1 gw1 203.0.113.1 -- isp -- 198.51.100.1 gw2 10.2.0.1 -- pc2 10.2.0.10
#   laptop 192.0.2.10 -- isp
set -euo pipefail
. "$(dirname "$0")/../lib.sh"
start_lab
node pc1 pc2 laptop
router gw1 gw2 isp
cable pc1 eth0 gw1 lan
cable gw1 wan isp one
cable gw2 wan isp two
cable pc2 eth0 gw2 lan
cable laptop eth0 isp three
addr pc1 eth0 10.1.0.10/24
addr gw1 lan 10.1.0.1/24
addr gw1 wan 203.0.113.1/24
addr isp one 203.0.113.254/24
addr isp two 198.51.100.254/24
addr gw2 wan 198.51.100.1/24
addr gw2 lan 10.2.0.1/24
addr pc2 eth0 10.2.0.10/24
addr laptop eth0 192.0.2.10/24
addr isp three 192.0.2.254/24
gateway pc1 10.1.0.1
gateway pc2 10.2.0.1
gateway gw1 203.0.113.254
gateway gw2 198.51.100.254
gateway laptop 192.0.2.254
# On the internet, private addresses are not carried
ip -n isp route add unreachable 10.0.0.0/8
web pc1
web pc2
tunnel() { # NODE MY_ADDRESS OTHER_ADDRESS MY_NET OTHER_NET
  ipsec "$1" <<C
connections {
  office {
    version = 2
    local_addrs = $2
    remote_addrs = $3
    proposals = aes256gcm16-prfsha384-ecp384
    dpd_delay = 10s
    local {
      auth = psk
      id = $2
    }
    remote {
      auth = psk
      id = $3
    }
    children {
      lan {
        local_ts = $4
        remote_ts = $5
        esp_proposals = aes256gcm16-ecp384
        start_action = trap
        dpd_action = trap
      }
    }
  }
}
secrets {
  ike-office {
    id-1 = 203.0.113.1
    id-2 = 198.51.100.1
    secret = "a-long-random-secret-only-for-the-lab"
  }
}
C
}
tunnel gw1 203.0.113.1 198.51.100.1 10.1.0.0/24 10.2.0.0/24
tunnel gw2 198.51.100.1 203.0.113.1 10.2.0.0/24 10.1.0.0/24
echo "Ready. Try: on pc1 ping -c 3 10.2.0.10   and   sudo ./swan gw1 --list-sas"
