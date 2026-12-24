#!/bin/sh
# Runs at the start of the container and writes the settings for the browser.
echo "window.config = { branch: \"${BRANCH:-branch not set}\" };" > /usr/share/nginx/html/config.js
