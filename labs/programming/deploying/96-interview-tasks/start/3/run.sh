#!/bin/bash
cd "$(dirname "$0")"
docker rm -f task3 > /dev/null 2>&1
docker run -d --name task3 -p 8203:80 -v "$PWD/nginx.conf:/etc/nginx/conf.d/default.conf:ro" -v "$PWD/dist:/usr/share/nginx/html:ro" nginx:1.30-alpine > /dev/null
sleep 1
docker logs task3 2>&1 | grep emerg
true
