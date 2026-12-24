# Shared by the scripts of all Rust labs. Each lab directory holds:
#   start/     the project you work on        solution/  one possible result
#   broken/    the project for the break-fix  fixed/     the repaired one
set -euo pipefail

lab_dir=$(cd "$(dirname "$0")" && pwd)
lab=$(basename "$lab_dir")
work="$HOME/rust-labs"

if ! command -v cargo > /dev/null; then
  echo "Cargo is missing. Install Rust first: https://www.rust-lang.org/tools/install" >&2
  exit 1
fi

# Copies a project to ~/rust-labs. Never overwrites your work.
copy_project() {
  local from="$lab_dir/$1" to="$work/$2"
  if [ -e "$to" ]; then
    echo "$to exists already. Run teardown.sh first if you want to start again." >&2
    exit 1
  fi
  mkdir -p "$work"
  cp -r "$from" "$to"
  echo "Ready: cd $to"
}

remove_projects() {
  rm -rf "${work:?}/$lab" "${work:?}/$lab-broken"
  echo "Deleted the copies of $lab in $work."
}
