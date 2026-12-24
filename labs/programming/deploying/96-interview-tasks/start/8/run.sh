#!/bin/bash
# Starts both services. Settings of the order service go into orders.env.
cd "$(dirname "$0")"
touch orders.env
docker network create task8 > /dev/null 2>&1
docker rm -f task8-orders task8-stock > /dev/null 2>&1
docker run -d --name task8-stock --network task8 -v "$PWD/stock.js:/stock.js:ro" node:24-slim node /stock.js > /dev/null
docker run -d --name task8-orders --network task8 -p 8208:3000 --env-file orders.env -v "$PWD/orders.js:/orders.js:ro" node:24-slim node /orders.js > /dev/null
sleep 1
