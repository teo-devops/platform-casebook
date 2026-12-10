#!/usr/bin/env bash
# Upgrade ONLY the control plane of the kind cluster to the given version.
# usage: step.sh v1.31.14 [extra args for kubeadm upgrade apply]
# Kubelets are never touched: they stay on the node image version.
set -euo pipefail
version="$1"; shift
cluster="${CLUSTER:-cp-only}"
cp_node="${cluster}-control-plane"
work="$(dirname "$0")/work"; mkdir -p "$work/bin"
bin="$work/bin/kubeadm-$version"

[[ -s "$bin" ]] || curl -sfL -o "$bin" "https://dl.k8s.io/release/$version/bin/linux/amd64/kubeadm"
chmod +x "$bin"
docker cp "$bin" "$cp_node:/usr/bin/kubeadm"

# Some networks cannot pull from the node containers (proxies, TLS inspection).
# LOAD_IMAGES=1 pulls on the host and loads into the control-plane node instead.
if [[ "${LOAD_IMAGES:-0}" == "1" ]]; then
  for img in $(docker exec "$cp_node" kubeadm config images list --kubernetes-version "$version" 2>/dev/null); do
    docker exec "$cp_node" crictl inspecti "$img" >/dev/null 2>&1 && continue
    docker pull -q "$img" >/dev/null
    kind load docker-image "$img" --name "$cluster" --nodes "$cp_node" >/dev/null 2>&1
  done
fi

echo "== kubeadm $(docker exec "$cp_node" kubeadm version -o short): upgrade plan"
docker exec "$cp_node" kubeadm upgrade plan "$version" 2>&1 | grep -E "^(kubelet|kube-apiserver|kube-proxy) " || true
echo "== kubeadm upgrade apply $version $*"
# kind nodes cannot read the host kernel config: ignore only that preflight check.
if docker exec "$cp_node" kubeadm upgrade apply "$version" -y \
     --ignore-preflight-errors=SystemVerification "$@" >"$work/apply-$version.log" 2>&1; then
  grep -E "SUCCESS|addon" "$work/apply-$version.log" || true
else
  tail -20 "$work/apply-$version.log"; exit 1
fi
