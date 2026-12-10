# Lab: upgrade the control plane only, keep kubelets three versions behind

Reproduces, on a laptop, the rehearsal behind [case 0001](../../docs/cases/0001-scale-in-and-cp-only-upgrade/README.md).
Full explanation: [docs/labs/kubeadm-cp-only-upgrade.md](../../docs/labs/kubeadm-cp-only-upgrade.md).

```bash
make all     # ~15 min: cluster, Cilium, workload, 1.31, 1.32 (twice), 1.33, kubelet restart
make down
```

Needs `docker`, `kind`, `kubectl`, `helm`, `curl` and about 4 GiB of free RAM.
Behind a proxy or TLS inspection, run with `LOAD_IMAGES=1` and pre-load the Cilium images with `kind load`.
