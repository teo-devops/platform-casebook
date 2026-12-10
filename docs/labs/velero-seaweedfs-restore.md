# Lab · Velero on SeaweedFS, with a restore you can measure

**Who this is for:** anyone replacing an unmaintained MinIO behind Velero, or anyone who has never timed a restore.
**What you need first:** Docker, kind, kubectl, curl, ~3 GiB of RAM, ~10 minutes. Code: [`labs/velero-seaweedfs-restore`](https://github.com/teo-devops/platform-casebook/tree/main/labs/velero-seaweedfs-restore).

## What it reproduces

A kind cluster with one worker; SeaweedFS 4.57 in a container next to it (master, volume server,
filer and S3 gateway in one process) with a bucket `velero`; Velero 1.19.0 with the AWS plugin
1.15.0 and the node agent, backing up volume data with Kopia. A namespace `shop` holds 64 MiB of
random data on a PersistentVolumeClaim and the checksum written when the data was created.

## Run it

```bash
git clone https://github.com/teo-devops/platform-casebook && cd platform-casebook/labs/velero-seaweedfs-restore
make all
make down
```

| Target | What it does | Measured on a laptop (2026-12-10) |
|---|---|---|
| `seaweedfs`, `velero` | S3 store, Velero pointed at it | location `Available` |
| `workload` | namespace with 64 MiB and its checksum | checksum OK |
| `backup` | backup of the namespace, volume included | 7 s; Kopia uploaded 67,108,947 bytes |
| `restore-test` | restore into `shop-restore-test` while `shop` keeps running | 9 s, checksum OK |
| `disaster` | delete the namespace, claim and data | namespace gone |
| `restore` | restore `shop` from the backup | 9 s, checksum OK |

## What it does not prove

- Throughput at scale: 64 MiB on one laptop disk says nothing about 2 TB over a 1 Gb/s link.
  Measure your own restore with the [runbook](../runbooks/velero-coverage-restore-test-and-move.md).
- Durability of SeaweedFS itself: one container, one disk, no replication.
- Immutability: Velero's documentation says it does not support it on its own bucket, so the
  lab does not enable object lock there.
- The volume type matters: kind's local-path provisioner creates `hostPath` volumes by default,
  which Velero's file-system backup skips. The claim asks for a `local` volume
  (`volumeType: local` annotation). Check what your CSI driver creates.

## Why it matters

The restore time is the only RTO that counts. A backup that has never been restored is a hypothesis.
