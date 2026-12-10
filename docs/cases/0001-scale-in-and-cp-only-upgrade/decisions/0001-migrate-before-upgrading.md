# ADR 0001 · Migrate before upgrading; upgrade only the control plane

- **Status:** accepted
- **Date:** 2026-12
- **Case:** [0001](../README.md)

## Context

Two of five servers leave the Kubernetes cluster for virtualization. The cluster also has to go from
Kubernetes 1.30 to 1.33 and its storage (Longhorn) from 1.5 to 1.8. Storage is replicated on the
workers' disks, and the control-plane node holds no data. After the shrink, only two nodes hold data,
so volumes go from three replicas to two. There is no spare hardware.

## Options

1. **Upgrade first, shrink later.** Standard in-place upgrade on five nodes: control plane, then
   drain each node, at each of three version steps. 15 drains with three replicas, plus 2 for the shrink.
2. **Shrink first, then a standard upgrade.** 3 version steps × 3 nodes = 9 drains, each leaving
   volumes on **one** copy.
3. **Shrink first, then upgrade storage in place and the control plane only.** 2 drains (the leaving
   nodes, data evacuated first). Kubelets stay on 1.30, three minors behind the API server.

## Decision

Option 3.

## Consequences

- Positive: two planned drains instead of 15–17. No moment with a single copy during upgrades. SSH
  needed on one node only.
- Negative: kubelets end at the maximum allowed skew. The next upgrade must move kubelets first,
  with drains at two replicas, one node at a time and with replicas evacuated first.
- Negative: the cluster runs without N-1 tolerance until a fourth node is approved.
- Required: rehearse the control-plane-only path before production (done: kubeadm ≥1.32 needs
  `--skip-phases=addon/kube-proxy` on clusters without kube-proxy).
