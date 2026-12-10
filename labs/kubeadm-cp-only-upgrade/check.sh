#!/usr/bin/env bash
# Health of the lab cluster after each step. Prints one line per check.
set -uo pipefail
label="${1:-check}"
cluster="${CLUSTER:-cp-only}"
k() { kubectl --context "kind-$cluster" "$@"; }

echo "== $label"
echo -n "apiserver: "; k version -o json 2>/dev/null | python3 -c 'import sys,json;print(json.load(sys.stdin)["serverVersion"]["gitVersion"])'
k get nodes --no-headers -o custom-columns='NODE:.metadata.name,READY:.status.conditions[-1].status,KUBELET:.status.nodeInfo.kubeletVersion'
for kind in ds cm; do
  if k -n kube-system get "$kind" kube-proxy >/dev/null 2>&1; then echo "kube-proxy $kind: PRESENT  <-- clashes with Cilium"
  else echo "kube-proxy $kind: absent"; fi
done
pod="probe-$(date +%s)"
k run "$pod" --image=registry.k8s.io/e2e-test-images/agnhost:2.52 --restart=Never \
  --overrides='{"spec":{"nodeName":"'"$cluster"'-worker2"}}' \
  --command -- sh -c 'curl -s -m5 http://echo.default.svc.cluster.local/hostname' >/dev/null
k wait --for=jsonpath='{.status.phase}'=Succeeded "pod/$pod" --timeout=90s >/dev/null 2>&1
echo -n "new pod on a 1.30 worker -> Service by DNS: "; k logs "$pod" 2>&1; echo
k delete pod "$pod" --wait=false >/dev/null
