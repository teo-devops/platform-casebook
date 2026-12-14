# Platform Casebook

**Real platform-engineering changes, written as audit and consulting reports, with the runbooks and labs to repeat them.**

**Who this is for:** CTOs, heads of platform, SREs and consultants who want to see how a risky infrastructure change is analysed, decided, rehearsed and executed. It is also training material.
**What you need first:** nothing specific to any company. Each case explains its own context.

## How to read it

| If you are… | Start with |
|---|---|
| a CTO or engineering manager | the **executive summary** and **audit findings** of a case |
| an engineer about to do something similar | the case's **analysis**, then the **runbooks** and the **lab** |
| running a training session | the case's **training handout** (`guide.html`), then the lab live |
| auditing your own platform | the **method** and **checklist** at the end of each case |

## Cases

| # | Case | Topics |
|---|---|---|
| [0001](cases/0001-scale-in-and-cp-only-upgrade/README.md) | Shrinking a production Kubernetes cluster and upgrading it without draining a single remaining node | kubeadm, version skew, Longhorn, Cilium without kube-proxy, change management |
| [0002](cases/0002-backup-target-and-restore/README.md) | Making Kubernetes backups restorable: off an unmaintained MinIO and onto their own failure domain | Velero, Kopia, MinIO, SeaweedFS, Proxmox Backup Server, 3-2-1, object lock, restore tests |
| [0003](cases/0003-python-environments/README.md) | A notebook server that would not start, traced to the system interpreter and fixed with one environment per project | Python, PEP 668, uv, venv, conda, Jupyter kernels, lockfiles, data science, DataOps, MLOps |
| [0004](cases/0004-bare-metal-vs-proxmox/README.md) | Same eight servers, two control models: reconciled Kubernetes for shared services, self-service VMs for projects | bare metal, Proxmox VE, Argo CD, GitOps, Terraform, Ansible, k3s, multi-tenancy, blast radius |
| [0005](cases/0005-agent-operated-paas/README.md) | An AI agent can deploy to the cloud, but the gates that matter must live outside the agent | AWS Amplify Gen 3, AI agents, agent skills, IAM, multi-account, hybrid cloud, VPC |
| [0006](cases/0006-nat-traversal-lab/README.md) | Measuring when a mesh VPN goes direct: one firewall rule on the router turned a direct path into a relayed one | Tailscale, Headscale, WireGuard, NAT traversal, DERP, STUN, iptables, conntrack, homelab |
| [0007](cases/0007-tailnet-policy-as-code/README.md) | A tailnet policy that proves its own boundaries: 37 tests, run on real nodes before anything is applied | Tailscale, Headscale, tailnet policy, grants, tags, GitOps, CI, homelab |

## Also here

- [Runbooks](runbooks/README.md): generic, parameterised, with gates, checks and rollback.
- [Labs](labs/README.md): reproducible rehearsals on a laptop.
- [Blog](blog/index.md): one idea per post, drawn from the cases.
- [Templates](templates/README.md): audit report, ADR, runbook.

## Related repositories

- [platform-proxmox](https://github.com/teo-devops/platform-proxmox): from bare-metal servers to a Proxmox VE cluster.
- [pve-platform-iac](https://github.com/teo-devops/pve-platform-iac): self-service VMs and k3s clusters on Proxmox, by pull request.
- [rpi-k3s-homelab](https://github.com/teo-devops/rpi-k3s-homelab): a K3s course on Raspberry Pi with Cilium and GitOps.
