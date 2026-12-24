#!/bin/bash
source ~/.bashrc
cd backups
read -p "Really? " answer
[ "$answer" = "y" ] || exit 0
tar czf shop-$(date +%F).tar.gz shop
upload-tool shop-*.tar.gz
rm shop-*.tar.gz
echo "done" > /dev/null
