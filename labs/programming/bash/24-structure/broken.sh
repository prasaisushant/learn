#!/usr/bin/env bash
source helpers.sh
PATH=$1
NAME=${PATH##*/}
say "file $NAME"
ls -l $PATH
