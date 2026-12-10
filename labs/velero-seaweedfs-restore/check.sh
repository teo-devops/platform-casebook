#!/usr/bin/env bash
# Verify the data in a namespace: the checksum written at creation must still match.
# usage: check.sh <namespace>
set -euo pipefail
ns="$1"
k() { kubectl --context "kind-${CLUSTER:-bkp}" "$@"; }
k -n "$ns" rollout status deploy/app --timeout=300s >/dev/null
pod="$(k -n "$ns" get pod -l app=shop -o jsonpath='{.items[0].metadata.name}')"
for _ in $(seq 1 60); do
  k -n "$ns" exec "$pod" -- test -f /data/orders.sha256 2>/dev/null && break
  sleep 2
done
echo -n "$ns: "
k -n "$ns" exec "$pod" -- sh -c 'cd / && sha256sum -c /data/orders.sha256 && du -h /data/orders.bin | cut -f1'
