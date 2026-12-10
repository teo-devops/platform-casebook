---
title: "A backup you have never restored is a hypothesis"
date: 2026-12-10
slug: backups-you-have-restored
series: platform-casebook
part: 2
case: "0002"
categories:
  - Kubernetes
  - Storage
  - Backup and recovery
---

# A backup you have never restored is a hypothesis

*Part 2 of the platform-casebook series.*

Before shrinking a production cluster from five nodes to three, the audit in case 0001 looked at
the backups. The pre-change backup covered 4 of the 7 namespaces with volumes. The etcd snapshot
was written to the etcd disk. Velero sent everything to a single MinIO server in a virtual
machine, and MinIO's community edition was archived in April 2026. Nobody had ever restored
anything. Coverage and the snapshot were fixed in the runbook, and a test restore became its first
step. Where the backups land is the part teams tend to postpone.

<!-- more -->

![Where the backups land: cluster, dedicated storage and an off-site copy, each a failure domain](../../cases/0002-backup-target-and-restore/diagrams/backup-architecture.svg)

## The tool was never the difference

To check whether this was one cluster's problem or a pattern, I scored three backup stacks
against the same eight questions: that cluster, the open-source Velero tooling I publish
(`Kubernetes-Backup-Tool` with `minIO-docker`), and the Proxmox Backup Server design of a
Proxmox platform, which stores on SeaweedFS on other hardware.

![Three backup stacks scored against the same eight criteria](../../cases/0002-backup-target-and-restore/diagrams/scorecard.svg)

My own Velero tooling scored no better than the cluster: a hand-kept namespace list, a weekly data
backup, plain HTTP, the default repository password, and a plugin pinned for Velero 1.13 while
the unpinned chart installs 1.18. The Proxmox design passed seven of eight with an ordinary tool.
It was written starting from "if the host goes down, a copy that lives on it goes with it" and
ends with a restore test. The Kubernetes tooling ends when `velero backup-location get` says
`Available`. None of the three keeps a copy out of reach of its own backup key.

## Coverage is a query, not a memory

"We back up everything" usually means "we back up what existed when the schedule was written".
The check takes two commands: list the namespaces that own PersistentVolumeClaims, list the
namespaces your schedules include, and print the difference. Run it before every change window
and keep it as an alert: Velero exposes `velero_backup_last_successful_timestamp`, so a daily
schedule older than 26 hours pages someone instead of being discovered during the disaster.

The same applies to what is not a namespace. A kubeadm control plane keeps its state in etcd; a
snapshot on the etcd disk protects you from nothing that takes the disk. Copy it off the node
before the window starts.

## The backup target is a failure domain of its own

A backup must survive the loss of what it protects. A virtual machine on the same hypervisor, the
same storage or the same admin credentials as the cluster does not: one incident reaches both. Put
the primary copy on its own hardware, a dedicated NAS or a small server, with an S3 endpoint that
still gets security fixes.

The MinIO community repository now says "no longer maintained"; its last release is from
October 2025. The code is still AGPL-3.0, so nothing breaks tomorrow, but the recovery path should
not depend on software that no longer gets security fixes. Maintained options exist for every
size:

| If you have | Consider |
|---|---|
| A small dedicated box or a few nodes | SeaweedFS (Apache-2.0): S3 with versioning, lifecycle expiry and object lock |
| Modest hardware across sites | Garage (AGPL-3.0); check its S3 feature set against your needs |
| A NAS with an S3 service and a support contract | The vendor's S3, after checking versioning and object lock |
| Ceph already in production | Ceph RGW; not worth running Ceph only for this |
| A need to stay on MinIO's code line | AIStor Free, single node, under its own licence |

Moving Velero is not a bucket copy. Create the new backup location, make it the default, set the
old one to `ReadOnly`, and retire it when its last backup expires.

## Velero cannot make its own bucket immutable, so keep a second copy

Ransomware and tired operators delete backups. The usual answer is object lock, which makes
objects impossible to overwrite or delete for a retention period. Velero's documentation says it
does not support that on its own bucket: it writes a backup and then rewrites its metadata, which
an immutable bucket refuses.

So keep immutability where Velero never writes. A copy job pushes the primary bucket to an
off-site bucket with versioning and object lock in governance mode, never deleting anything there,
and it holds the only key to that bucket. SeaweedFS has no S3 bucket-replication API, so that job
is a tool such as `rclone copy` or SeaweedFS's own filer sync. That gives you the 3-2-1 rule: three
copies, two media, one off-site, and one of them out of reach of the credentials an attacker would
steal first.

## A restore you measured is your RTO

Recovery time (RTO) is a number only after you restore. We rehearsed the target design with
Velero 1.19.0 and SeaweedFS 4.57 in a disposable cluster: a namespace with 64 MiB on a volume
was backed up in 7 seconds and restored into a scratch namespace in 9 seconds,
while the original kept running. Then we deleted the original and restored it in 9
seconds. The checksum matched every time. On a laptop those figures say nothing about your
terabytes. They show that the procedure works, and that timing it costs nothing.

Do the same once a month on real data: restore the latest backup of one namespace into
`<namespace>-restore-test` with `--namespace-mappings`, let the application owner check the data,
write down the time, delete the scratch namespace. Production is never touched.

## What to take to your own platform

- Every namespace with a volume is in a schedule, and an alert fires when a schedule stops succeeding.
- The primary backup lives on its own hardware, on S3 software that still gets security fixes.
- A second copy sits off-site under object lock, written by a job whose key Velero does not have.
- One namespace is restored every month, and the time it takes is your RTO.

Commands for all four: [runbook](../../runbooks/velero-coverage-restore-test-and-move.md).
Rehearsal: [lab](../../labs/velero-seaweedfs-restore.md).

Full case, written as an audit report: [Case 0002](../../cases/0002-backup-target-and-restore/README.md).
