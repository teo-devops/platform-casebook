# Go / no-go for a maintenance window

**When to use:** before any window that touches cluster-scoped components (CNI, storage, control plane, CRDs, ingress).
**Who:** the operator who executes and a second person who reads this list and ticks it.
**Expected result:** the window starts with every item ticked, or it does not start.

## Before the window

- [ ] Announced to every tenant whose namespaces are affected, with time and expected impact.
- [ ] Baseline saved **off the cluster**:
  ```bash
  kubectl --context $CTX get nodes -o wide > baseline-nodes.txt
  kubectl --context $CTX get pods -A --no-headers | grep -vE 'Running|Completed' > baseline-not-running.txt
  helm --kube-context $CTX list -A > baseline-helm.txt
  kubectl --context $CTX -n longhorn-system get volumes.longhorn.io --no-headers | awk '{print $2,$3}' | sort | uniq -c > baseline-volumes.txt
  ```
- [ ] All volumes `healthy` (or each exception explained in writing).
- [ ] Fresh backup **completed** for every namespace with data:
  ```bash
  velero --kubecontext $CTX backup create pre-$WINDOW-$(date +%Y%m%d) \
    --include-namespaces "$NS_WITH_DATA" --default-volumes-to-fs-backup \
    --snapshot-volumes=false --ttl 720h --wait
  ```
- [ ] For control-plane or node changes: etcd snapshot **copied off the node** (see the control-plane runbook, step 1).
- [ ] The last test restore is recent enough to trust (date: ____).
- [ ] Rollback for this window read aloud before starting.

## Abort criteria (decided now, not during the window)

Stop and roll back if any of these happens:
- a volume becomes `faulted`;
- a node is `NotReady` for more than 5 minutes;
- a component you removed on purpose reappears (for example the `kube-proxy` DaemonSet);
- GitOps reports drift or degradation in something you did not touch;
- any node goes above 90 % memory.

## After the window

- [ ] Same commands as the baseline, compared line by line.
- [ ] Entry in the version log: date, component, from → to, reference to the change request, checks run.
- [ ] One message to the tenants with the result.
