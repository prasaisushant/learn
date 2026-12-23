#!/usr/bin/env python3
"""Dynamic inventory: ask the API instead of reading a file."""
import json
import urllib.request

with urllib.request.urlopen("http://10.9.0.5:8000/api/devices") as answer:
    devices = json.load(answer)

print(json.dumps({
    "routers": {"hosts": [d["name"] for d in devices if d["role"] == "router"]},
    "_meta": {"hostvars": {d["name"]: {"ansible_host": d["address"], "loopback": d["loopback"]} for d in devices}},
}))
