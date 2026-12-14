# Labs

**Who this is for:** engineers who want to see a behaviour with their own eyes before trusting it in production.
**What you need first:** Docker, plus kind, kubectl (and helm for some labs) for the Kubernetes ones, on a laptop with ~4 GiB of free RAM.

Each lab copies **the shape that matters** of a real cluster (not the whole system), asks a few yes/no questions, and ships with a Makefile that runs end to end.

| Lab | Questions it answers | Case |
|---|---|---|
| [kubeadm control-plane-only upgrade](kubeadm-cp-only-upgrade.md) | Can the API server go 1.30 → 1.33 with kubelets on 1.30? Does kubeadm reinstall kube-proxy? | [0001](../cases/0001-scale-in-and-cp-only-upgrade/README.md) |
| [Velero on SeaweedFS, measured restore](velero-seaweedfs-restore.md) | Does Velero work against a MinIO replacement? How long does a restore take? | [0002](../cases/0002-backup-target-and-restore/README.md) |
| [Mesh VPN NAT traversal, measured in containers](mesh-vpn-nat-traversal.md) | When do two Tailscale nodes go direct, and when through the relay? What does the router's own firewall change? | [0006](../cases/0006-nat-traversal-lab/README.md) |
| [Tailnet policy as code, enforced by real nodes](tailnet-policy-as-code.md) | Do a policy's tests hold with real traffic? Would one widened grant be caught before it is applied? | [0007](../cases/0007-tailnet-policy-as-code/README.md) |
