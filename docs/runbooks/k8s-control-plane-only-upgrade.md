# Upgrade the control plane only (kubeadm), keep kubelets inside the skew

**Symptom / when to use:** you need a newer API server (an operator or controller requires it), and draining workers is expensive or risky, for example with replicated storage on few nodes.
**Who:** an operator with SSH to the control-plane node, plus a second person on the checklist.
**Expected result:** the API server is on the target minor, kubelets are unchanged and within three minors, and every workload behaves as before.

!!! warning "Price"
    Kubelets may lag the API server by **three** minors at most. After using this runbook, the next
    upgrade must move kubelets first. Write that down with an owner and a date.

## 0. Gates

1. [Go / no-go](go-no-go-window.md) passed.
2. Every add-on supports the target version (CNI, CSI, ingress, operators). Check each vendor's matrix.
3. `kubectl get --raw /metrics | grep apiserver_requested_deprecated_apis` shows nothing that the target removes.
4. Operators use their **own** kubectl, within ±1 of the target, not the node's.
5. Rehearsed on a disposable cluster with the same shape: [lab](../labs/kubeadm-cp-only-upgrade.md).

## 1. etcd snapshot, off the node

```bash
kubectl -n kube-system exec etcd-$CP -- etcdctl --endpoints=https://127.0.0.1:2379 \
  --cacert=/etc/kubernetes/pki/etcd/ca.crt --cert=/etc/kubernetes/pki/etcd/server.crt \
  --key=/etc/kubernetes/pki/etcd/server.key snapshot save /var/lib/etcd/snap-$(date +%Y%m%d).db
scp $CP:/var/lib/etcd/snap-*.db ./        # a copy on the same disk protects nothing
```

## 2. One minor per window, on the control-plane node only

```bash
# X = next minor; repository pkgs.k8s.io/core:/stable:/v1.X/deb/
sudo apt-mark unhold kubeadm && sudo apt-get update && sudo apt-get install -y kubeadm=1.X.Y-* && sudo apt-mark hold kubeadm
apt-cache policy kubelet                     # unchanged: kubeadm does not pull kubelet
sudo kubeadm config images pull --kubernetes-version v1.X.Y
sudo kubeadm upgrade plan
sudo kubeadm upgrade apply v1.X.Y [--skip-phases=addon/kube-proxy]
```

**`--skip-phases=addon/kube-proxy` is mandatory from kubeadm 1.32** if the cluster has no kube-proxy
(Cilium or another CNI in replacement mode). Without it, kubeadm recreates the kube-proxy DaemonSet,
ConfigMap and RBAC. On 1.31 the flag does not exist, and kubeadm skips the addon by itself when its
ConfigMap is missing.

## 3. Checks after each step

| Check | Expected |
|---|---|
| `kubectl -n kube-system get ds,cm kube-proxy` | `NotFound` for both (clusters without kube-proxy) |
| `kubectl get nodes -o wide` | every node `Ready`, kubelets on the old version |
| `cilium status` (or your CNI's health) | healthy, reports the new API server version |
| application smoke tests | same result as the baseline |
| `kubectl -n kube-system get cm kubeadm-config -o yaml` | from 1.31, `kubeadm.k8s.io/v1beta4` |

## Rollback

- kubeadm rolls back static manifests if `upgrade apply` fails midway.
- After a completed step, the previous manifests and etcd data are in
  `/etc/kubernetes/tmp/kubeadm-backup-manifests-*` and `kubeadm-backup-etcd-*` on the node.
- Last resort: `etcdutl snapshot restore` of the snapshot from step 1 into a new data directory,
  and point the etcd static manifest at it.
- If kube-proxy appeared by mistake: delete its DaemonSet, ConfigMap, ServiceAccount, Role,
  RoleBinding and the `kubeadm:node-proxier` ClusterRoleBinding, then check that no `KUBE-SVC-*`
  chains remain in `iptables-save` on any node.
