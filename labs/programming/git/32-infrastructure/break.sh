#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
lab="$HOME/broken-gitops"
[ -e "$lab" ] && { echo "$lab exists already. Run teardown.sh first."; exit 1; }
mkdir -p "$lab"
cd "$lab"
export GIT_AUTHOR_NAME=Ben GIT_AUTHOR_EMAIL=ben@example.com GIT_COMMITTER_NAME=Ben GIT_COMMITTER_EMAIL=ben@example.com
git init -q --bare -b main config.git
git clone -q config.git config 2> /dev/null
cd config
git switch -q -C main
mkdir -p environments/production
printf 'version=1.3.0\n' > environments/production/menu.env
git add . && git commit -q -m "Describe production"
printf 'version=1.4.0\n' > environments/production/menu.env
git commit -q -am "Production: 1.4.0"
git push -q -u origin main
cd ..
cat > agent.sh <<'AGENT'
#!/usr/bin/env bash
# Brings the state from Git into the cluster. Runs every minute.
cd "$(dirname "$0")"
[ -d agent-clone ] || git clone -q config.git agent-clone
git -C agent-clone pull -q --ff-only > /dev/null 2>&1
cp agent-clone/environments/production/* cluster/
echo "in sync"
AGENT
mkdir cluster
GIT_CONFIG_GLOBAL=/dev/null bash agent.sh > /dev/null
cd config
git config user.name Ben
git config user.email ben@example.com
printf 'version=1.4.1\n' > environments/production/menu.env
git commit -q -a --amend -m "Production: 1.4.1"
git push -q --force origin main
echo "Broken. The agent is $lab/agent.sh, the cluster is $lab/cluster"
