#!/usr/bin/env bash
branch=$1
from=~/bash/reports/$branch
to="~/bash/archive/$branch"
mkdir -p $to
for f in "$from/*.csv"; do
  mv $f $to
  echo Moved: $(basename $f) '-> $branch'
done
