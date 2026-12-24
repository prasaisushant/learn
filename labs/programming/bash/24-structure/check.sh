#!/usr/bin/env bash
# Use: bash check.sh ~/bash/cup        (the directory of your tool)
. "$(dirname "$0")/../check-lib.sh"
if [[ ! -d ${1:-} ]]; then
  echo "Usage: bash check.sh DIRECTORY_OF_YOUR_TOOL" >&2
  exit 2
fi
src=$(realpath "$1")
workdir
cp -r "$src" "my cup"
d="$PWD/my cup"
cup="$d/bin/cup"
ls "$d" "$d/bin" "$d/lib" > before 2>&1

check "price" "960" "$("$cup" price 3 2>&1)"
out=$("$cup" price x 2>err.txt); code=$?
check "price: not a number, code 1, nothing on standard output" "1 []" "$code [$out]"
check "slug" "flat-white-large" "$("$cup" slug "Flat White (large)" 2>&1)"
check "works from another directory" "320" "$(cd / && "$cup" price 1 2>&1)"
ln -s "$cup" cuplink
check "works through a symbolic link" "320" "$(./cuplink price 1 2>&1)"
out=$("$cup" dance 2>err.txt); code=$?
check "unknown command: code, nothing on standard output" "2 []" "$code [$out]"
check "help names all commands" "yes" "$(h=$("$cup" --help 2>/dev/null); [[ $h == *price* && $h == *slug* ]] && echo yes || echo no)"
printf '#!/usr/bin/env bash\ncmd_hello() { echo "hello $1"; }\n' > "$d/lib/cmd-hello.sh"
check "a new command is only a new file" "hello Omar" "$("$cup" hello Omar 2>&1)"
check "functions can be loaded without running anything" "" "$(bash -c 'for f in "$1"/lib/*.sh; do source "$f"; done' _ "$d" 2>&1)"
check "die is defined only once" "1" "$(grep -rhE '^ *(function +)?die *(\(\))? *\{' "$src" --include='*' | wc -l)"
if command -v shellcheck > /dev/null; then
  check "ShellCheck is silent" "" "$(cd "$src" && shellcheck -x -P SCRIPTDIR -f gcc bin/cup lib/*.sh 2>&1)"
else
  echo "(ShellCheck is not installed, so this check is left out)"
fi
finish
