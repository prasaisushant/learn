#!/bin/sh
echo "Starting the cash desk"
export TZ=Europe/Oslo
node server.js
echo "The cash desk has ended"
