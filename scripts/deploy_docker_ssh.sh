#!/usr/bin/env bash
# Copy the docker/ folder to each Pi and start RabbitMQ (Docker option).
# Usage: ./deploy_docker_ssh.sh pi1 pi2 pi3
# Needs docker/env/<host>.env.example copied to docker/env/<host>.env with real values.
set -euo pipefail
for host in "$@"; do
  echo "== $host =="
  ssh "$host" "mkdir -p ~/edge-iot-messaging"
  rsync -az --exclude 'env/' docker/ "$host:~/edge-iot-messaging/"
  scp "docker/env/${host}.env" "$host:~/edge-iot-messaging/.env"
  ssh "$host" "cd ~/edge-iot-messaging && docker compose up -d"
done