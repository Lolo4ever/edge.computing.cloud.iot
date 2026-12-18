#!/usr/bin/env bash
# Usage:
#   first server:   ./install_k3s.sh init   <TOKEN>
#   other servers:  ./install_k3s.sh join   <TOKEN> <FIRST_SERVER_HOST>
# Prereq on Raspberry Pi OS: enable memory cgroups in /boot/firmware/cmdline.txt
#   (append: cgroup_memory=1 cgroup_enable=memory) and reboot.
set -euo pipefail
MODE="${1:?init|join}"; TOKEN="${2:?token}"

case "$MODE" in
  init) curl -sfL https://get.k3s.io | K3S_TOKEN="$TOKEN" sh -s - server --cluster-init ;;
  join) curl -sfL https://get.k3s.io | K3S_TOKEN="$TOKEN" sh -s - server \
          --server "https://${3:?first server host}:6443" ;;
  *) echo "unknown mode"; exit 1 ;;
esac
# 3 server nodes with embedded etcd give a highly available control plane.