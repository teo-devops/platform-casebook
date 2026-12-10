# Labs

**Who this is for:** engineers who want to see a behaviour with their own eyes before trusting it in production.
**What you need first:** Docker, kind, kubectl (and helm for some labs) on a laptop with ~4 GiB of free RAM.

Each lab copies **the shape that matters** of a real cluster (not the whole system), asks a few yes/no questions, and ships with a Makefile that runs end to end.

| Lab | Questions it answers | Case |
|---|---|---|
| [kubeadm control-plane-only upgrade](kubeadm-cp-only-upgrade.md) | Can the API server go 1.30 → 1.33 with kubelets on 1.30? Does kubeadm reinstall kube-proxy? | [0001](../cases/0001-scale-in-and-cp-only-upgrade/README.md) |
| [Velero on SeaweedFS, measured restore](velero-seaweedfs-restore.md) | Does Velero work against a MinIO replacement? How long does a restore take? | [0001](../cases/0001-scale-in-and-cp-only-upgrade/README.md) |
