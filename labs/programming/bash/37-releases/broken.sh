#!/usr/bin/env bash
cd $HOME/shop
rm -rf old
mv app old
tar xzf ../shop.tar.gz -C app
if curl -s http://127.0.0.1:1/ > /dev/null; then
  echo ok
else
  rm -rf app
  mv old app
fi
