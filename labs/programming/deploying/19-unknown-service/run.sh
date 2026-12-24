#!/bin/bash
# (Re)starts the unknown service with the settings in my.conf. Set FILES=1024 for more open files.
cd "$(dirname "$0")"
docker rm -f cellar > /dev/null 2>&1
docker run -d --name cellar --network theatre -p 8190:7000 --ulimit nofile="${FILES:-64}:${FILES:-64}" \
  -v "$PWD/my.conf:/etc/theatre.conf:ro" -v "$PWD/conf/licence.key:/etc/license.key:ro" \
  -v theatre-data:/data cellar > /dev/null
