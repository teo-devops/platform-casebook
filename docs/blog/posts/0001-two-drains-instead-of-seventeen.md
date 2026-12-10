---
title: "Two drains instead of seventeen: shrinking and upgrading a bare-metal Kubernetes cluster"
date: 2026-12-11
slug: two-drains-instead-of-seventeen
series: platform-casebook
part: 1
case: "0001"
categories:
  - Kubernetes
  - Storage
  - Change management
---

# Two drains instead of seventeen

*Part 1 of the platform-casebook series.*

A five-node bare-metal cluster had to lose two servers and, in the same quarter, move three Kubernetes minors. Its volumes live on the workers' own disks, so after the shrink every volume would keep two copies instead of three. The textbook upgrade drains every node at every version step. That meant seventeen moments with fewer copies than normal.

<!-- more -->

![The route: five maintenance windows, only the first one drains nodes](../../cases/0001-scale-in-and-cp-only-upgrade/diagrams/route.svg)

## Count exposure, not steps

The question that settled the plan was not "how many steps" but **how many times does each plan leave data with fewer copies than normal**. Upgrading first, on five nodes: 3 steps × 5 drains, plus the 2 of the shrink. Shrinking first and then upgrading only what does not need a drain: 2.

Two standards make the second plan possible:

- The **version skew policy** lets kubelets run up to three minors behind the API server. Upgrade the control plane from 1.30 to 1.33 and leave the kubelets alone.
- **Longhorn upgrades engines live**, volume by volume, without detaching them.

## The rehearsal found what the documentation did not say

On a disposable kind cluster with the same shape (no kube-proxy, Cilium in replacement mode, a single control plane), the control plane went 1.30 → 1.33. On 1.31 everything was quiet. On 1.32, `kubeadm upgrade apply` **reinstalled kube-proxy**, a DaemonSet that would have fought Cilium for every Service in production. The fix is `--skip-phases=addon/kube-proxy`. The lab is [here](../../labs/kubeadm-cp-only-upgrade.md).

![What kubeadm upgrade apply touches; the last phase must be skipped from 1.32](../../cases/0001-scale-in-and-cp-only-upgrade/diagrams/kubeadm-phases.svg)

## The audit found what the plan got wrong

- The official Longhorn manifest **resets the default StorageClass to three replicas**. On a cluster with two data nodes, every new volume would have been degraded after each storage upgrade.
- The plan **drained before evacuating replicas**. Data moves first, then pods.
- The pre-change backup covered **four of seven** namespaces with volumes, and the etcd snapshot sat on the etcd disk.

## What to take to your own platform

List every component you removed or replaced on purpose, and check whether your upgrader or vendor manifest puts its default back. Then make sure your backup covers everything the change touches, and restore it once before you need it.

Full case, written as an audit report: [Case 0001](../../cases/0001-scale-in-and-cp-only-upgrade/README.md).
