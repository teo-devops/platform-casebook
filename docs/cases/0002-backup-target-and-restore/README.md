# Case 0002 · Making Kubernetes backups restorable: off an unmaintained MinIO and onto their own failure domain

**Who this is for:** CTOs, heads of platform and engineers responsible for backups of self-hosted Kubernetes and virtualization, who need to know whether their backups would survive the incident they exist for. You do not need to know the platforms behind the case.
**What you need first:** what a Kubernetes namespace and a PersistentVolume are, and what S3 object storage is. Every other term is explained where it first appears and in the [glossary](#glossary).

**Type:** backup and disaster-recovery audit, with a target design · **Stack:** Velero (Kopia), MinIO, SeaweedFS, Proxmox Backup Server · **Outcome:** three backup stacks scored against the same eight criteria; eight findings; a target design rehearsed end to end (a namespace restored and verified in 9 s); a migration that never leaves the platform without a readable backup.

Training handout with all diagrams: [guide.html](guide.html).

!!! tip "Read next"
    **Blog posts from this case:**
    [A backup you have never restored is a hypothesis](../../blog/posts/0002-backups-you-have-restored.md)

    **Runbooks:** [Velero: coverage, restore test, new object store](../../runbooks/velero-coverage-restore-test-and-move.md) ·
    [go / no-go](../../runbooks/go-no-go-window.md)

    **Labs:** [Velero on SeaweedFS, measured restore](../../labs/velero-seaweedfs-restore.md)

    **Related case:** [0001 · Scale-in and control-plane-only upgrade](../0001-scale-in-and-cp-only-upgrade/README.md), where this audit started.

---

## 1. Executive summary

While preparing a risky change on a production Kubernetes cluster ([case 0001](../0001-scale-in-and-cp-only-upgrade/README.md)), the backups were the safety net. Looked at closely, the net had holes: the pre-change backup covered 4 of the 7 namespaces with data, volumes were backed up weekly, the etcd snapshot sat on the etcd disk, everything went to **a single MinIO server in a virtual machine**, and **no restore had ever been run**. On top of that, MinIO's community edition stopped being maintained and its repository was archived in April 2026.

To see which problems belonged to that cluster and which were patterns, the same eight criteria were applied to two more stacks: the open-source Velero tooling I publish (`Kubernetes-Backup-Tool` with `minIO-docker`), and the backup design of a Proxmox platform (`pve-platform-iac`, Proxmox Backup Server on SeaweedFS).

![Three backup stacks scored against the same eight criteria](diagrams/scorecard.svg)

- **The risk:** a backup that covers a hand-kept list of namespaces, lives in the same failure domain as the cluster, on software that no longer gets security fixes, and has never been restored. It might work. Nobody knows.
- **The pattern:** the Kubernetes stacks miss most criteria; the Proxmox layer meets all but one. The difference is not the tools. The Proxmox design was written as a recovery procedure, the Kubernetes ones as an installation.
- **The decision:** one maintained S3 store (SeaweedFS) on dedicated hardware for every backup layer, a second copy off-site under object lock that the backup tools cannot write, schedules that cover every namespace by default, a daily data backup, and a restore test every month ([ADR](decisions/0001-maintained-s3-immutable-copy.md)).
- **What was validated:** Velero 1.19.0 against SeaweedFS 4.57 in a disposable cluster: a 64 MiB volume backed up in 7 s, restored into a scratch namespace in 9 s while production kept running, and restored again in 9 s after deleting the namespace, the checksum matching each time.
- **Residual risk, accepted and written down:** Velero's repository password is still the default one until the next fresh installation (changing it would lock out existing backups); the store is a single SeaweedFS server until the off-site copy runs; restore times are known for 64 MiB, not yet for production volumes.

---

## 2. Situation

| | Production cluster (case 0001) | Kubernetes-Backup-Tool + minIO-docker | pve-platform-iac |
|---|---|---|---|
| What is protected | Kubernetes namespaces and volumes | Kubernetes namespaces and volumes | Virtual machines, containers, node configuration |
| Tool | Velero, file-system backup with Kopia | Velero via Helm, file-system backup with Kopia | Proxmox Backup Server 4 (deduplicated, incremental) |
| Store | One MinIO server in a VM | "External MinIO"; the companion repo runs MinIO in Docker | SeaweedFS S3 on other hardware |
| Data schedule | Weekly | Weekly, 14-day retention | Nightly; keeps 7 daily, 4 weekly, 6 monthly |
| Configuration | Daily | Daily, 30-day retention | `/etc/pve` with a systemd timer |
| What is included | A list of namespaces | A list of namespaces (`includedNamespaces`) | Every guest (`--all 1`) except the backup server itself |
| Encryption | Not verified | Velero's default repository password | Client-side, key stored outside the infrastructure |
| Transport | Not verified | `http://` in the example values | HTTPS (PBS refuses plain HTTP) |
| Integrity check | None | None | Weekly verify job, each chunk at most every 30 days |
| Restore test | Never | None documented | Monthly, documented |

![Backups today: one failure domain](diagrams/backup-today.svg)

## 3. Constraints

1. **On-premises.** No cloud provider snapshots; the clusters run on bare metal or on Proxmox.
2. **Open source, small team.** Whatever replaces MinIO has to be run by the same people who run the platform.
3. **Velero does not support immutability on its own bucket.** It writes a backup, then rewrites its metadata; its documentation says object lock and similar options may break it ([backup reference](https://velero.io/docs/v1.19/backup-reference/)).
4. **No gap in protection.** Old backups must stay restorable until they expire, while new ones go to the new store.
5. **The repository password cannot be rotated in place.** Velero's documentation: change it before the first backup to a repository, or lose access to the older backups.

---

## 4. Analysis

### 4.1 Eight criteria, one question each

| # | Criterion | The question it answers |
|---|---|---|
| 1 | Coverage is automatic | Is a namespace created tomorrow backed up without anyone remembering to add it? |
| 2 | Data RPO of one day or less | How much work is lost, and did someone choose that number? |
| 3 | Store on its own hardware | Does the backup survive the loss of the platform it protects? |
| 4 | Store still receives fixes | Is the recovery path running software that gets security fixes? |
| 5 | Encrypted with your own key | Can someone with the bucket read the data? |
| 6 | TLS to the store | Can someone on the network read or alter it in transit? |
| 7 | Second copy, off-site and immutable | Does a stolen key, a bad script or ransomware leave one copy intact? |
| 8 | Restore tested on a schedule | Is the RTO a measured number or a hope? |

They are the 3-2-1 rule (three copies, two media, one off-site), the usual "one immutable copy" extension, and the one criterion that makes the others real: the restore test.

### 4.2 Why the Proxmox layer scores better

Not because Proxmox Backup Server is better than Velero. Its design document is written as a recovery procedure: it starts from "if the host goes down, a copy that lives on it goes with it", puts the store on other hardware, encrypts on the client, stores the key in a password manager "right now", schedules verification, and ends with "a copy that has never been restored is not tested". The Kubernetes tooling is written as an installation guide: it ends when `velero backup-location get` says `Available`.

### 4.3 Where the store should live

| Option | Licence | Fits | Watch out |
|---|---|---|---|
| SeaweedFS | Apache-2.0 | One box to many; S3 with versioning, lifecycle expiry and object lock, plus a filer | No S3 bucket-replication API: the second copy is a copy job or its own filer sync |
| Garage | AGPL-3.0 | Small geo-distributed clusters on modest hardware | Smaller S3 feature set: check versioning and object lock against your needs |
| RustFS | Apache-2.0 | MinIO-compatible behaviour | Young project: rehearse before trusting it with backups |
| NAS S3 service | Vendor | Dedicated hardware with a support contract | Check versioning and object lock in the vendor's documentation |
| Ceph RGW | LGPL | When Ceph already runs | Too much to operate only for an S3 endpoint |
| AIStor Free | Proprietary, free licence | Staying on MinIO's code line, single node | Licence terms; no distributed mode |
| Cloud object storage | Provider | The off-site copy | Egress cost when you restore |

State on 2026-12-10: the `minio/minio` repository says "no longer maintained", is archived, and its last release is from October 2025. SeaweedFS released 4.57 on 2026-12-07.

### 4.4 Immutability without breaking Velero

Object lock makes objects impossible to delete or overwrite for a retention period; in governance mode a privileged identity can still lift it, in compliance mode nobody can. Velero cannot run on such a bucket, so immutability goes on a **second** bucket that only a copy job writes: `rclone copy` (which never deletes at the destination) or SeaweedFS's own filer sync, into a versioned bucket with object lock, off-site, with a key the cluster never sees. Proxmox Backup Server has its own answer for the same need (sync jobs to a second datastore); the principle is identical.

### 4.5 Recovery scenarios

| Scenario | What is lost | Restored from | Order |
|---|---|---|---|
| A namespace deleted or corrupted | One application | Latest Velero backup in the primary store | `velero restore create --from-backup …` |
| A cluster lost | All workloads | GitOps repository for manifests, Velero for data and cluster resources | New cluster → Velero pointed at the store (read-only first) → restore data namespaces → let GitOps reconcile |
| The backup store lost | Nothing yet, but no safety net | The off-site copy | New store → copy back → point Velero and PBS at it → first backup and restore test |
| Site or credentials lost | Everything reachable with one key | The off-site immutable copy | As above, from the off-site copy, with keys from the password manager |

The last row is why the encryption key and the off-site credentials live in a password manager outside the infrastructure: a backup you cannot decrypt is not a backup.

---

## 5. Decision

Recorded as [ADR 0001 · One maintained S3 on dedicated hardware for every backup layer, plus an immutable off-site copy](decisions/0001-maintained-s3-immutable-copy.md).

![Where the backups land](diagrams/backup-architecture.svg)

**What it costs**

- One more system to run: SeaweedFS on its own hardware, with its own updates and disk monitoring.
- A single SeaweedFS server is a single point of failure until the off-site copy runs; that copy is part of the decision, not an extra.
- A monthly restore test takes an hour of an engineer and of the application owner.
- The default repository password stays until the next fresh Velero installation; the rehearsed cluster rebuild is the moment to change it.

---

## 6. Validation before production

Rehearsed in a disposable kind cluster ([lab](../../labs/velero-seaweedfs-restore.md), run twice end to end on 2026-12-10).

| Question | Answer |
|---|---|
| Does Velero 1.19.0 with the AWS plugin 1.15.0 work against SeaweedFS 4.57? | **Yes.** The location reports `Available`; the backup completes with no errors or warnings. |
| Is volume data really in the backup, not only the manifests? | **Yes,** for a `local` PersistentVolume: Kopia uploaded 67,108,947 bytes and the bucket holds 67 MB. Velero's file-system backup skips `hostPath` volumes. |
| Can you test a restore without touching production? | **Yes.** `--namespace-mappings shop:shop-restore-test` restored into a scratch namespace in 9 s while `shop` kept running. |
| After losing the namespace, does the restore bring the data back intact? | **Yes,** in 9 s, checksum verified. Velero's `restore-wait` init container holds the application until the data is in place. |
| Does object lock on Velero's own bucket work? | **Not tested.** Velero's documentation says it is not supported; the design keeps immutability on the second copy. |

Limits: 64 MiB on a laptop says nothing about the throughput of production volumes; one SeaweedFS container has no redundancy of its own.

---

## 7. Audit findings

| # | Pattern | What would have happened | Severity | Correction |
|---|---|---|---|---|
| F1 | **Coverage by a hand-kept list** | A namespace created after the schedule is not backed up. In the tooling, `cluster-config` also excludes the application namespaces, so a new one gets neither its data nor, if forgotten in both lists, its manifests | High | Back up every namespace by default and exclude by label; alert on namespaces with PVCs missing from the last backup ([runbook](../../runbooks/velero-coverage-restore-test-and-move.md)) |
| F2 | **The recovery path runs software that no longer gets fixes** | MinIO community is archived; `minIO-docker` pins a March 2025 release, seven months older than the last one | High | Move to a maintained store; keep the old one read-only until its backups expire |
| F3 | **Version pins that drift apart** | The tooling pins the AWS plugin to v1.9.0 (Velero 1.13) but not the chart, which installs Velero 1.18.2 today; the compatible plugin is 1.14.x | High | Pin chart, Velero and plugin together from the official compatibility table; bump them in one change |
| F4 | **Redundancy that is not** | `minIO-docker` runs erasure coding over four folders of one disk: it detects corruption but survives no disk failure. The production store is one server | Medium | Redundancy across disks or machines, and a second copy elsewhere |
| F5 | **Every copy reachable with one key** | A stolen or misused Velero key, or ransomware on the store, deletes every backup | High | Off-site copy under object lock, written only by a copy job with its own key |
| F6 | **An RPO nobody chose** | Up to seven days of data lost for every application, decided by a cron line | Medium | The application owner states the RPO; the default is daily |
| F7 | **A restore that has never happened** | The first restore is during the incident, with unknown duration and unknown gaps | High | Monthly restore into a scratch namespace, time recorded as the RTO |
| F8 | **Encryption and transport left at their defaults** | Plain HTTP to the store; Velero's repository password is the default for every installation, so anyone with the bucket and the documentation can read the data | Medium | TLS to the store; set your own repository password before the first backup of a new installation, kept in a password manager |

---

## 8. Execution

| Window | Change | Check | Rollback |
|---|---|---|---|
| S1 · store | SeaweedFS on dedicated hardware, HTTPS, a versioned bucket per client (Velero, PBS) with its own identity | `aws s3 ls` with each identity sees only its bucket | Nothing depends on it yet |
| S2 · new location | Velero: new backup location as default, old MinIO set to `ReadOnly` | One manual backup completes in the new location; a restore test from it passes | Default back to the old location, `ReadWrite` |
| S3 · schedules | Daily data backup of every namespace with volumes, exclusions by label; weekly full | Coverage check prints nothing ([runbook](../../runbooks/velero-coverage-restore-test-and-move.md)) | Previous schedules from Git |
| S4 · second copy | Off-site bucket with versioning and object lock; nightly copy job with its own key | An object deleted in the primary is still in the off-site copy; deletion in the off-site copy is refused | Disable the job; nothing in the primary changes |
| S5 · alerts and test | Alert on `velero_backup_last_successful_timestamp`; first monthly restore test with the owner | Alert fires when a schedule is paused; restore time recorded | — |
| S6 · retire MinIO | After the last backup in the old location passes its TTL | No backup lists the old location | Keep it read-only longer |

The same store receives Proxmox Backup Server's datastore through its own bucket and identity; the PBS side keeps its existing design and gains the same off-site copy.

---

## 9. A method you can reuse

1. **Score every backup stack against the same criteria**, including the ones you think are fine: the contrast shows whether a problem is the tool or the way it was written down.
2. **Write the backup as a recovery procedure**, starting from "this is lost, now what", not from "install the tool".
3. **Make coverage the default**: include everything, exclude by label, alert on what is missing.
4. **Give the backup its own failure domain**: hardware, admin credentials and software maintenance.
5. **Keep one copy out of reach** of every credential the platform holds.
6. **Measure the restore**: the time it takes is your RTO; the age of the backup is your RPO.

**Checklist for your own platform**

- [ ] A namespace or VM created today is in tomorrow's backup without anyone touching a list.
- [ ] Someone who owns the application chose its RPO.
- [ ] The store runs on hardware the platform does not, on software that still gets security fixes.
- [ ] The data is encrypted with a key you chose, and that key is in a password manager outside the infrastructure.
- [ ] One copy is off-site and immutable, written by a job whose key the platform never sees.
- [ ] Something was restored this month, and the time it took is written down.

---

## Appendix A · Further reading

- Velero: [Backup reference, "Cannot support backup data immutability"](https://velero.io/docs/v1.19/backup-reference/), [File system backup](https://velero.io/docs/v1.19/file-system-backup/) (repository password, `hostPath` limitation), [issue #8686](https://github.com/velero-io/velero/issues/8686), [AWS plugin compatibility](https://github.com/velero-io/velero-plugin-for-aws)
- SeaweedFS: [S3 Object Lock and Retention](https://github.com/seaweedfs/seaweedfs/wiki/S3-Object-Lock-and-Retention), [S3 API support](https://github.com/seaweedfs/seaweedfs/wiki/Amazon-S3-API)
- MinIO: [community repository notice](https://github.com/minio/minio)
- The stacks scored here: [Kubernetes-Backup-Tool](https://github.com/teo-devops/Kubernetes-Backup-Tool), [minIO-docker](https://github.com/teo-devops/minIO-docker), [pve-platform-iac, section 11 of the bootstrap guide](https://github.com/teo-devops/pve-platform-iac/blob/main/docs/bootstrap.md)

## Appendix B · Public incidents with the same shape

- **GitLab.com, January 2017.** After an accidental deletion on the primary database, several backup mechanisms turned out not to work, and hours of data were lost (F7).
- **Code Spaces, June 2014.** An attacker with access to the company's cloud console deleted its data and its backups, reachable with the same credentials; the company closed (F5).

## Glossary

| Term | Meaning |
|---|---|
| RPO | Recovery point objective: how much data you can lose, the age of the newest usable backup |
| RTO | Recovery time objective: how long recovery takes |
| 3-2-1 | Three copies, on two kinds of media, one of them off-site |
| Object lock | S3 feature that prevents deleting or overwriting an object for a retention period (governance or compliance mode) |
| Failure domain | Everything that fails together: hardware, site, admin credentials, software |
| Kopia | The uploader Velero uses to copy volume data into a deduplicated, encrypted repository |
| Backup storage location (BSL) | Velero's pointer to a bucket; can be `ReadWrite` or `ReadOnly` |
| Proxmox Backup Server (PBS) | Proxmox's deduplicating backup server for virtual machines and containers |
