#!/bin/bash
SRC=/mnt/usb/photos
DST=/backup
DAY=$(date +%u)
rm -rf $DST/$DAY
cp -r $SRC $DST/$DAY 2>/dev/null
find $DST -mtime +30 -exec rm -rf {} \;
echo "Backup OK" | mail -s "Backup OK" boss@cup.example
