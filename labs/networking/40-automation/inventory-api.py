#!/usr/bin/env python3
"""Dynamic inventory: ask the API instead of reading a file."""
import json
import urllib.request

with urllib.request.urlopen("http://10.9.0.5:8000/api/devices") as answer:
    devices = json.load(answer)

routers = [d for d in devices if d.get("role") == "router"]


def variables(device):
    """What Ansible should know about one router. A missing value gets an empty one."""
    return {
        "ansible_host": device["address"],
        "loopback": device.get("loopback", ""),
        "links": device.get("links", []),
    }


print(json.dumps({
    "routers": {"hosts": [d["name"] for d in routers]},
    "_meta": {"hostvars": {d["name"]: variables(d) for d in routers}},
}, indent=2))
