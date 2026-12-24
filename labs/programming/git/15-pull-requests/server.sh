# Shared by setup.sh and break.sh: makes a "server" whose branch main is protected.
make_server() { # make_server DIRECTORY
  git init -q --bare -b main "$1"
  cat > "$1/hooks/update" <<'HOOK'
#!/bin/sh
# Runs on the server for each branch that somebody pushes: update NAME OLD NEW
if [ "$1" = refs/heads/main ] && [ "$PR_BUTTON" != yes ]; then
  echo "error: Changes must be made through a pull request."
  exit 1
fi
HOOK
  chmod +x "$1/hooks/update"
}
