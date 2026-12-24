# Common part of all check.sh scripts. It only reads your repository.
good=0; total=0
check() { # check "description" COMMAND...
  total=$((total + 1))
  if "${@:2}" >/dev/null 2>&1; then
    good=$((good + 1)); echo "ok     $1"
  else
    echo "WRONG  $1"
  fi
}
report() {
  echo "$good of $total correct"
  [ "$good" -eq "$total" ]
}
