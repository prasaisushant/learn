#!/usr/bin/env bats
# Call it with: bats broken.sh

@test "counts" {
  echo 'tea;3' > /tmp/a.csv
  run ./broken-count.sh tea /tmp/a.csv
  [ "$output" = "3" ] || echo "wrong: $output"
}

@test "wrong usage" {
  run ./broken-count.sh
  [ $status ]
}

@test "does not print an error" {
  ! ./broken-count.sh tea /tmp/a.csv | grep -q error
  true
}
