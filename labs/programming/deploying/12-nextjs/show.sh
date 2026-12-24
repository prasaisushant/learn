#!/bin/bash
# Prints the visible text of a page, without the HTML. Example: ./show.sh http://localhost:8130/order
curl -s "$1" | sed -e 's/<!-- -->//g' | grep -oE '<(h1|p)>[^<]+' | sed 's/<[^>]*>//'
