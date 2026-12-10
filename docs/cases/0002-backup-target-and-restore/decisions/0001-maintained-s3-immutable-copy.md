# ADR 0001 · One maintained S3 on dedicated hardware for every backup layer, plus an immutable off-site copy

- **Status:** accepted
- **Date:** 2026-12
- **Case:** [0002](../README.md)

## Context

Kubernetes backups (Velero) go weekly to a single MinIO server in a virtual machine, from a
hand-kept list of namespaces, and have never been restored. MinIO's community edition is archived
and no longer gets security fixes. The virtualization layer already backs up with Proxmox Backup
Server to SeaweedFS on other hardware. Velero does not support immutability on its own bucket.

## Options

1. **Keep MinIO, add a second server.** Cheapest today; the recovery path stays on unmaintained
   software. Rejected.
2. **AIStor Free.** Stays on MinIO's code line with a free licence; single node, licence terms to
   track, a second product line next to SeaweedFS for PBS.
3. **Cloud object storage as the only store.** No hardware to run; egress cost and restore time
   over the internet for every restore, including the monthly test.
4. **SeaweedFS on dedicated hardware for every layer, plus an off-site immutable copy.** One
   store to run, already used by PBS; versioning, lifecycle expiry and object lock; the off-site
   copy covers the store's own failure.

## Decision

Option 4: SeaweedFS on dedicated hardware, one bucket and one identity per client (Velero, PBS),
and a nightly copy to an off-site bucket with versioning and object lock, written only by the copy
job.

## Consequences

- Positive: one maintained store for both layers; every criterion of the scorecard is reachable;
  the migration keeps old backups restorable (old location read-only until they expire).
- Negative: one more system to run and monitor; a single server until the off-site copy runs.
- Required: daily data schedule covering every namespace by default; a monthly restore test with
  the application owner; alerts on the last successful backup; Velero's repository password
  changed at the next fresh installation; encryption keys and off-site credentials in a password
  manager outside the infrastructure.
