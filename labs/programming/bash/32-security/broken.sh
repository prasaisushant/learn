#!/usr/bin/env bash
# broken.sh PROGRAM SECONDS: restart PROGRAM after SECONDS
if [[ $1 != *";"* && $1 != *"|"* ]]; then
  if [[ $2 -le 60 ]]; then
    echo "$(date) restart $1" >> /tmp/restart.log
    bash -c "sleep $2; echo restarting $1"
  fi
fi
