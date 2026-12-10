# Upgrade Longhorn in place, one minor at a time

**Symptom / when to use:** Longhorn must move forward (security, or a Kubernetes version it does not support yet), and volumes must stay attached.
**Who:** platform operator.
**Expected result:** manager and engines on the new version, every volume `healthy` with its replica count, old engine image unused.

!!! danger "No downgrade"
    Longhorn does not go back to a previous version. The backup taken in the go / no-go is the rollback.

## 0. Gates

1. [Go / no-go](go-no-go-window.md) passed; **no degraded volumes**.
2. Only one minor per window (1.5 → 1.6 → 1.7 → 1.8).
3. From 1.6, the manager refuses to start if any volume still runs an engine older than the minimum
   supported: every volume, detached ones included, on the current engine.
4. After a live upgrade, volumes keep running on the **old instance managers** until they are
   remounted. Before the next minor, remount them (scale the workload to 0 and back, through Git).

## 1. Download and patch the manifest

```bash
V=1.6.4
curl -sfLo longhorn-$V.yaml https://raw.githubusercontent.com/longhorn/longhorn/v$V/deploy/longhorn.yaml
# The official manifest ships the default StorageClass with numberOfReplicas "3".
# If your cluster runs with fewer replicas, applying it as-is makes every NEW volume ask for 3.
sed -i "s/numberOfReplicas: \"3\"/numberOfReplicas: \"$REPLICAS\"/" longhorn-$V.yaml
grep -n 'numberOfReplicas: "' longhorn-$V.yaml
kubectl diff -f longhorn-<installed>.yaml   # the live state must match the installed manifest
```

## 2. Manager

```bash
kubectl apply -f longhorn-$V.yaml
kubectl -n longhorn-system rollout status ds/longhorn-manager --timeout=15m
```

## 3. Engines, one volume at a time (canary first)

```bash
EI=longhornio/longhorn-engine:v$V
for vol in $(kubectl -n longhorn-system get volumes.longhorn.io -o name); do
  kubectl -n longhorn-system patch $vol --type merge -p "{\"spec\":{\"engineImage\":\"$EI\"}}"
  # wait: currentImage = $EI, robustness healthy, all replicas back before the next one
done
kubectl -n longhorn-system get engineimages.longhorn.io   # old image: refCount 0
```

Start with one volume of a non-critical workload you can test end to end.

## 4. Checks

Volumes `healthy`; `kubectl get sc longhorn -o jsonpath='{.parameters.numberOfReplicas}'` still shows your count; application smoke tests pass.

## Rollback

There is none in place: restore from the backup. That is why the backup is a gate, not a suggestion.
