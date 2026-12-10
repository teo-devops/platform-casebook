# Runbooks

**Who this is for:** operators who execute changes on self-managed Kubernetes (kubeadm, bare metal or VMs).
**What you need first:** cluster-admin access, SSH to the control-plane node, a working backup tool.

Each runbook has the same shape: **Symptom / When to use · Who · Expected result**, then numbered steps with a check after each one and a rollback.

| When you need to… | Runbook |
|---|---|
| decide whether a maintenance window can start | [Go / no-go for a maintenance window](go-no-go-window.md) |
| remove nodes from a cluster whose storage is replicated on its own disks | [Scale-in with replicated storage](k8s-scale-in-replicated-storage.md) |
| move the API server several minors without draining workers | [Control-plane-only upgrade](k8s-control-plane-only-upgrade.md) |
| upgrade Longhorn one minor at a time with no downtime | [Longhorn live upgrade](longhorn-live-upgrade.md) |
| prove backups cover every volume, test a restore, or move Velero to another object store | [Velero: coverage, restore test, new object store](velero-coverage-restore-test-and-move.md) |
| fix a notebook or kernel that will not start, or clean the Python of a data workstation | [Python workstation audit and clean-up](python-workstation-audit.md) |

Variables used in all of them: `CTX` (kubectl context), `NODE` (node name), `CP` (control-plane node),
`NS_WITH_DATA` (comma-separated namespaces that own PersistentVolumeClaims), `REPLICAS` (target replica count).
