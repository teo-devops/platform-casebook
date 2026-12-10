# Scale-in a Kubernetes cluster whose storage lives on its own nodes

**Symptom / when to use:** nodes must leave the cluster (hardware reassigned, decommission) and persistent volumes are replicated on the nodes' disks (Longhorn; same idea for Rook-Ceph or OpenEBS).
**Who:** platform operator, plus the network team if switch ports change.
**Expected result:** the nodes are gone, every volume is `healthy` with the new replica count, and no volume ever dropped below that count during the process.

## 0. Gates

1. [Go / no-go](go-no-go-window.md) passed.
2. **Capacity:** memory in use on the remaining nodes stays under your threshold (for example 70 %). If not, reduce load first, **through Git** if workloads are GitOps-managed.
3. **Replica feasibility:** count the nodes that will still hold data. With hard anti-affinity, the replica count cannot exceed that number.
4. **PodDisruptionBudgets:** `kubectl get pdb -A` shows nothing with `ALLOWED DISRUPTIONS 0` outside the storage namespace. Fix those in the workload repos.

## 1. Lower the replica count (only if the remaining data nodes require it)

```bash
kubectl -n longhorn-system patch settings.longhorn.io default-replica-count --type merge -p "{\"value\":\"$REPLICAS\"}"
for v in $(kubectl -n longhorn-system get volumes.longhorn.io -o name); do
  kubectl -n longhorn-system patch "$v" --type merge -p "{\"spec\":{\"numberOfReplicas\":$REPLICAS}}"
done
# The default StorageClass is generated from a ConfigMap: change it there, not on the StorageClass.
kubectl -n longhorn-system get cm longhorn-storageclass -o yaml \
  | sed "s/numberOfReplicas: \"[0-9]\"/numberOfReplicas: \"$REPLICAS\"/" | kubectl apply -f -
```

**Check:** all volumes `healthy`; `kubectl get sc longhorn -o jsonpath='{.parameters.numberOfReplicas}'` prints `$REPLICAS`.
**Remember:** every future Longhorn upgrade ships this ConfigMap with its default. See the [live upgrade runbook](longhorn-live-upgrade.md).

## 2. Evacuate the data of one node, then drain it

```bash
kubectl cordon $NODE
kubectl -n longhorn-system patch nodes.longhorn.io $NODE --type merge \
  -p '{"spec":{"allowScheduling":false,"evictionRequested":true}}'
# wait until no replica remains on the node and nothing is unhealthy
watch "kubectl -n longhorn-system get replicas.longhorn.io -o jsonpath='{range .items[*]}{.spec.nodeID}{\"\\n\"}{end}' | grep -c $NODE"
kubectl drain $NODE --ignore-daemonsets --delete-emptydir-data --grace-period=60 --timeout=15m
```

**Check:** `0` replicas on the node; volumes `healthy`; ingress and DNS pods running elsewhere.
**Never** do two nodes at the same time.

## 3. Repeat step 2 for each leaving node

## 4. Remove the nodes

```bash
# CNI cleanup first if your CNI keeps per-node state (Cilium example):
kubectl -n kube-system exec "$(kubectl -n kube-system get pods -l k8s-app=cilium --field-selector spec.nodeName=$NODE -o name)" -- cilium-dbg cleanup --all -f
kubectl -n longhorn-system delete nodes.longhorn.io $NODE
kubectl delete node $NODE
```

Then `kubeadm reset -f` on the machine **and reinstall the OS** before it joins anything else. Partial cleanups of iptables have cut SSH on nodes in practice.

## 5. Validate

Compare against the baseline; run your application smoke tests; check memory per node.

## Rollback

| Reached | How to go back |
|---|---|
| Step 1 | Raise the replica count again; Longhorn rebuilds |
| Step 2 (cordoned / drained) | `kubectl uncordon $NODE`; `allowScheduling: true`, `evictionRequested: false` |
| Step 4 (node deleted) | `kubeadm join` again while the machine is still on the cluster network |
| Data loss | Restore from the backup taken in the go / no-go |
