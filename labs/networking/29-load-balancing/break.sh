#!/usr/bin/env bash
# Two faults: one page fails every third time, the other always.
. "$(dirname "$0")/../lib.sh"
touch "$RUN/sick-web3"
python3 - "$RUN/haproxy.cfg" <<'PY'
import sys
path = sys.argv[1]
web, api = open(path).read().split("backend api\n")
web = web.replace("  option httpchk GET /health\n", "")
api = api.replace("GET /health", "GET /healthz")
open(path, "w").write(web + "backend api\n" + api)
PY
systemctl kill -s USR2 --kill-whom=main netlab-haproxy
sleep 3
echo "Something is broken now. On client:"
echo "1. for i in 1 2 3 4 5 6; do curl http://10.1.0.80/; done"
echo "2. curl -i http://10.1.0.80/api/"
