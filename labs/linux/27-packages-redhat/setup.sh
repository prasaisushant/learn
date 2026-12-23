#!/usr/bin/env bash
# Starts a container of the Red Hat family with this directory as /lab. It is deleted at exit.
set -euo pipefail
command -v docker >/dev/null || { echo "Install Docker first: sudo apt install docker.io" >&2; exit 1; }
here=$(cd "$(dirname "$0")" && pwd)
exec docker run --rm -it --name lab-redhat -v "$here:/lab:ro" amazonlinux:2023 bash
