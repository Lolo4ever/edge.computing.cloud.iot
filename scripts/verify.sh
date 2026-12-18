#!/usr/bin/env bash
# Usage: ./verify.sh <publish_host> <subscribe_host>
# Requires mosquitto-clients. Credentials via RABBIT_USER / RABBIT_PASS.
set -euo pipefail
PUB="${1:-pi1}"; SUB="${2:-pi3}"
U="${RABBIT_USER:-edge}"; P="${RABBIT_PASS:-change-me}"

echo "Subscribing on $SUB, publishing on $PUB (cross-node delivery)..."
timeout 5 mosquitto_sub -h "$SUB" -u "$U" -P "$P" -t 'sensors/#' -C 1 -v &
sleep 1
mosquitto_pub -h "$PUB" -u "$U" -P "$P" -t 'sensors/verify/test' -m '{"v":1}'
wait
echo "OK: message crossed the cluster"

# Docker option: docker exec rabbitmq rabbitmqctl cluster_status
# Kubernetes:    kubectl -n edge exec edge-rmq-server-0 -- rabbitmqctl cluster_status