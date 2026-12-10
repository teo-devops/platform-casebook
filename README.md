# platform-casebook

[![License: Apache-2.0](https://img.shields.io/badge/code-Apache--2.0-blue.svg)](LICENSE)
[![Docs: CC BY 4.0](https://img.shields.io/badge/docs-CC%20BY%204.0-lightgrey.svg)](LICENSE-docs.md)
[![Status: beta](https://img.shields.io/badge/status-beta-orange.svg)](CHANGELOG.md)

**Real platform-engineering changes — Kubernetes, bare metal, Proxmox, IaC and MLOps — written as audit and consulting reports, with the runbooks and labs to repeat them.**

```
  real change ──▶ analysis ──▶ decision (ADR) ──▶ rehearsal (lab) ──▶ runbook ──▶ execution
       │              │                                   │                        │
       └── anonymised case report ◀── audit findings ◀────┴──── what went wrong ◀──┘
```

> [!NOTE]
> Beta (v0.1.0). One case published; more are on the way (Proxmox, GitOps, MLOps platforms).

| | |
|---|---|
| **Read it** | <https://teo-devops.github.io/platform-casebook/> |
| **Cases** | [`docs/cases/`](docs/cases/README.md) |
| **Runbooks** | [`docs/runbooks/`](docs/runbooks/README.md) |
| **Labs** | [`labs/`](labs/) (code) · [`docs/labs/`](docs/labs/README.md) (explanation) |
| **Templates** | [`docs/templates/`](docs/templates/README.md) |

Start with the guide: [docs/README.md](docs/README.md).

## Case 0001 in one paragraph

A shared bare-metal Kubernetes cluster gave two of its five servers to virtualization and had to move from 1.30 to 1.33 in the same quarter, with its volumes replicated on the workers' own disks. Shrinking first and upgrading only the control plane cut the number of node drains from seventeen to two. A rehearsal caught `kubeadm` ≥1.32 reinstalling kube-proxy next to Cilium. The audit fixed seven plan defects before execution, including a vendor manifest that silently resets the storage replica count. [Read the case](docs/cases/0001-scale-in-and-cp-only-upgrade/README.md).

## Case 0002 in one paragraph

Velero wrote weekly to a single MinIO server in a virtual machine, from a hand-kept list of namespaces, and nothing had ever been restored. Scoring three backup stacks against the same eight criteria (that cluster, the open-source Velero tooling, and Proxmox Backup Server on SeaweedFS) showed the difference is not the tool but whether the backup was written as a recovery procedure. The decision: one maintained S3 on dedicated hardware, an immutable off-site copy, coverage by default and a monthly restore test, rehearsed with a namespace restored and verified in 9 s. [Read the case](docs/cases/0002-backup-target-and-restore/README.md).

## Working with the repository

```bash
make help        # targets
make check       # shellcheck, yamllint, no Mermaid, no client names, strict site build
make serve       # preview the site locally
make lab-run     # run the case 0001 lab end to end (kind)
make new-post    # scaffold a blog post (see below)
```

## Writing a new case or post

Every case and post follows one format, enforced by `make check` (and CI):
[`skills/casebook-post`](skills/casebook-post/SKILL.md) is the procedure, usable as an agent skill
(Claude Code or any `SKILL.md` reader), and [its format spec](skills/casebook-post/references/format.md)
is what the checker verifies.

```bash
make new-case SLUG=<slug> TITLE="<outcome>" ADR_SLUG=<slug> ADR_TITLE="<decision>"
make new-post SLUG=<slug> CASE=0001 TITLE="<title>"
make diagrams    # SVGs are generated from docs/cases/*/diagrams/_src/build.py
make check
```

Install the skill: `ln -s "$PWD/skills/casebook-post" ~/.claude/skills/casebook-post`.

## License

Code under [Apache-2.0](LICENSE). Text and diagrams under [CC BY 4.0](LICENSE-docs.md).

Versión en español: [README.es.md](README.es.md).
