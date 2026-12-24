#!/usr/bin/env bash
# Creates ~/gitops-lab: a repository with the configuration of two environments, and an empty "cluster".
set -euo pipefail
lab="$HOME/gitops-lab"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
export GIT_AUTHOR_NAME=Ben GIT_AUTHOR_EMAIL=ben@example.com GIT_COMMITTER_NAME=Ben GIT_COMMITTER_EMAIL=ben@example.com
git init -q --bare -b main config.git
git clone -q config.git config 2> /dev/null
cd config
git switch -q -C main
mkdir -p environments/test environments/production
printf 'version=1.4.0\nreplicas=1\n' > environments/test/menu.env
printf 'version=1.3.0\nreplicas=3\n' > environments/production/menu.env
git add . && git commit -q -m "Describe test and production"
git push -q -u origin main
git config user.name "You"
git config user.email "you@example.com"
cd ..
mkdir -p cluster/test cluster/production
echo "Created $lab/config.git, your clone $lab/config, and the empty $lab/cluster"
