#!/usr/bin/env bash
# Use: bash check.sh ~/bash/urlparts.sh
. "$(dirname "$0")/../check-lib.sh"
need "${1:-}"
s=$(realpath "$1")

check "everything" $'scheme: https\nhost:   shop.example\nport:   8443\npath:   /menu/tea.html\nquery:  size=large' "$(bash "$s" 'https://shop.example:8443/menu/tea.html?size=large' 2>&1)"
check "only a host, https" $'scheme: https\nhost:   cup.example\nport:   443\npath:   /' "$(bash "$s" 'https://Cup.Example' 2>&1)"
check "http, slash at the end" $'scheme: http\nhost:   cup.example\nport:   80\npath:   /' "$(bash "$s" 'http://cup.example/' 2>&1)"
check "a URL inside the query" $'scheme: http\nhost:   a.example\nport:   80\npath:   /go\nquery:  to=https://b.example:1/x?y' "$(bash "$s" 'http://a.example/go?to=https://b.example:1/x?y' 2>&1)"
check "query without a path" $'scheme: http\nhost:   a.example\nport:   81\npath:   /\nquery:  a=b/c' "$(bash "$s" 'http://a.example:81?a=b/c' 2>&1)"
check "not a URL" "not a URL: hello [2]" "$(bash "$s" hello 2>&1 >/dev/null) [$(bash "$s" hello >/dev/null 2>&1; echo $?)]"
finish
