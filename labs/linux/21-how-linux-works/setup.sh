#!/usr/bin/env bash
# Builds a small program with its own shared library. Needs root and gcc.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo" >&2; exit 1; }
command -v gcc >/dev/null || { echo "Install gcc first: sudo apt install gcc libc6-dev" >&2; exit 1; }
src=$(mktemp -d)
trap 'rm -rf "$src"' EXIT
mkdir -p /opt/lab-greet/lib /opt/lab-greet/bin
cat > "$src/greet.c" <<'EOF'
#include <stdio.h>
void greet(const char *name) { printf("Hello %s, from the library\n", name); }
EOF
cat > "$src/main.c" <<'EOF'
#include <stdio.h>
#include <string.h>
void greet(const char *name);
int main(void) {
    char name[64] = "";
    FILE *f = fopen("/etc/lab-greet.conf", "r");
    if (!f) { perror("/etc/lab-greet.conf"); return 1; }
    if (!fgets(name, sizeof name, f)) name[0] = '\0';
    name[strcspn(name, "\n")] = '\0';
    fclose(f);
    greet(name);
    return 0;
}
EOF
gcc -shared -fPIC -Wl,-soname,libgreet.so.1 -o /opt/lab-greet/lib/libgreet.so.1 "$src/greet.c"
gcc -o /opt/lab-greet/bin/lab-greet "$src/main.c" /opt/lab-greet/lib/libgreet.so.1
ln -sf /opt/lab-greet/bin/lab-greet /usr/local/bin/lab-greet
echo /opt/lab-greet/lib > /etc/ld.so.conf.d/lab-greet.conf
ldconfig
rm -f /etc/lab-greet.conf
echo Mia > /etc/lab-greet.conf
echo "Ready. Run: lab-greet"
