#!/usr/bin/env bash
answer=$(curl -s -X POST http://127.0.0.1:8099/orders -d "{\"customer\": \"$1\", \"total\": $2}")
nr=$(echo $answer | grep -o '"nr": "[^"]*"' | cut -d'"' -f4)
echo "created: $nr"
exit 0
