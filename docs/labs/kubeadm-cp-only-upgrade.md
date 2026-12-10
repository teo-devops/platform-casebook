# Lab · kubeadm control-plane-only upgrade on a cluster without kube-proxy

**Who this is for:** anyone about to upgrade a kubeadm cluster that uses Cilium (or another CNI) in kube-proxy replacement mode.
**What you need first:** Docker, kind, kubectl, helm, ~4 GiB of RAM, ~15 minutes. Code: [`labs/kubeadm-cp-only-upgrade`](https://github.com/teo-devops/platform-casebook/tree/main/labs/kubeadm-cp-only-upgrade).

## What it reproduces

A cluster with one control plane and two workers, nodes on Kubernetes 1.30, **no kube-proxy** and Cilium 1.19 with `kubeProxyReplacement=true`. A small Deployment and Service run on the workers. Only the control plane is upgraded, 1.30 → 1.31 → 1.32 → 1.33, using the official kubeadm binary for each version, as an operator would on a real node.

## Run it

```bash
git clone https://github.com/teo-devops/platform-casebook && cd platform-casebook/labs/kubeadm-cp-only-upgrade
make all          # LOAD_IMAGES=1 make all behind a proxy or TLS inspection
make down
```

| Target | What it does | What you should see |
|---|---|---|
| `up`, `cilium`, `workload` | cluster, CNI, sample app, baseline | API server 1.30, no kube-proxy, Service reachable |
| `step-131` | kubeadm 1.31 `upgrade apply` | API server 1.31, kubelets 1.30, **kube-proxy still absent** |
| `step-132-unsafe` | kubeadm 1.32 without flags | **kube-proxy DaemonSet and ConfigMap PRESENT** |
| `clean-kube-proxy`, `step-132` | remove it, re-apply 1.32 with `--skip-phases=addon/kube-proxy` | absent again |
| `step-133` | 1.33 with the flag | API server 1.33, kubelets 1.30, Service reachable from a new pod |
| `restart-cp-kubelet` | restart the 1.30 kubelet on the control plane | it boots with the config written by kubeadm 1.33 |

## What it does not prove

- Storage behaviour: Longhorn needs iSCSI and real disks.
- Your container runtime version: kind ships its own containerd.
- One preflight check (`SystemVerification`) is ignored because a kind node cannot read the host's kernel config. On a real node, ignore nothing.

## Why it matters

From kubeadm 1.32 the addon phase reinstalls kube-proxy even when the cluster never had it. Next to Cilium in replacement mode, both would program Services. The flag is one line in a runbook; finding out in production is an outage.
