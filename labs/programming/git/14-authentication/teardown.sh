#!/usr/bin/env bash
# Stops the servers and removes the directories of this lab.
here="$(cd "$(dirname "$0")" && pwd)"
bash "$here/server.sh" stop "$HOME/ssh-lab/server"
bash "$here/server.sh" stop "$HOME/broken-ssh/server"
rm -rf "$HOME/ssh-lab" "$HOME/broken-ssh"
echo "Stopped the servers and removed ~/ssh-lab and ~/broken-ssh"
echo "Your keys lab_you and lab_deploy and the two entries in ~/.ssh/config are still there. Delete them yourself."
echo "Next time, the practice server has a new key. Remove the old one with: ssh-keygen -R '[127.0.0.1]:2222'"
