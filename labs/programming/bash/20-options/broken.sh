#!/usr/bin/env bash
n=1
for arg in $*; do
  case $arg in
    -n) n=$2 ;;
    --loud) loud=1 ;;
    -h|--help) echo "help yourself" ;;
    *) name=$arg ;;
  esac
done
for i in $(seq $n); do
  [ $loud ] && echo "HELLO ${name^^}" || echo "hello $name"
done
