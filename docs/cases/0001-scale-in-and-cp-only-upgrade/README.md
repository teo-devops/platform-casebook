# Case 0001 · Shrinking a production Kubernetes cluster and upgrading it without draining a single remaining node

**Who this is for:** CTOs, heads of platform and senior engineers who run Kubernetes on their own hardware and need to change capacity and versions without putting data at risk. You do not need to know the platform behind the case.
**What you need first:** basic Kubernetes vocabulary (node, pod, control plane). Every other term is explained where it first appears and in the [glossary](#glossary).

**Type:** technical audit and change plan · **Stack:** kubeadm, Cilium (eBPF, no kube-proxy), Longhorn, Velero, Argo CD · **Outcome:** two node drains instead of seventeen, one critical upgrade defect found in rehearsal, seven defects in the plan corrected before execution.

Training handout with all diagrams: [guide.html](guide.html).

!!! tip "Read next"
    **Blog posts from this case:**
    [Two drains instead of seventeen](../../blog/posts/0001-two-drains-instead-of-seventeen.md) ·
    [A backup you have never restored is a hypothesis](../../blog/posts/0002-backups-you-have-restored.md)

    **Runbooks:** [go / no-go](../../runbooks/go-no-go-window.md) ·
    [scale-in with replicated storage](../../runbooks/k8s-scale-in-replicated-storage.md) ·
    [control-plane-only upgrade](../../runbooks/k8s-control-plane-only-upgrade.md) ·
    [Longhorn live upgrade](../../runbooks/longhorn-live-upgrade.md) ·
    [Velero: coverage, restore test, new object store](../../runbooks/velero-coverage-restore-test-and-move.md)

    **Labs:** [kubeadm control-plane-only upgrade](../../labs/kubeadm-cp-only-upgrade.md) ·
    [Velero on SeaweedFS, measured restore](../../labs/velero-seaweedfs-restore.md)

---

## 1. Executive summary

A shared, bare-metal Kubernetes cluster had to **give two of its five servers to the virtualization team** and, in the same quarter, **move three Kubernetes minor versions** (1.30 → 1.33) so a new networking component could be installed. The cluster keeps its persistent data on the workers' own disks, replicated by Longhorn.

- **The risk:** with three nodes left, only two can hold data, so every volume drops from three copies to two. Any node drain during the upgrades would leave volumes with **a single copy**. The textbook upgrade drains every node at every version step: **15 drains**.
- **The decision:** shrink first, then upgrade **without draining any remaining node**. Storage is upgraded in place, and only the control plane is upgraded. Kubelets stay three versions behind, which is the maximum the Kubernetes version skew policy allows. **2 drains in total**, both on the nodes that leave, with their data evacuated beforehand.
- **What was validated:** a rehearsal on a disposable cluster that reproduced the production shape. It showed that from 1.32 onwards, `kubeadm upgrade apply` **silently reinstalls kube-proxy** on clusters that replaced it with Cilium. That would have clashed with the CNI in production. The fix is one flag, and it is now mandatory in the runbook.
- **What the audit corrected:** seven defects in the written plan. Among them, the official storage manifest would have **reset the replica count to three** on every upgrade, and the pre-change backup covered only four of the seven namespaces with data.
- **Where the backups land:** a single MinIO server in a virtual machine, on software archived in April 2026. The recommended target is dedicated hardware with a maintained S3 (SeaweedFS was rehearsed: a 64 MiB namespace restored in 9 s), plus an off-site copy under object lock that Velero never writes ([appendix B](#appendix-b-where-the-backups-land)).
- **Residual risk, accepted and written down:** no N-1 capacity after the change (memory at ~89 % before load reduction), a one-week recovery point objective (RPO) for volumes, and a version skew that the next upgrade must pay back by moving kubelets first.

![The route: five maintenance windows](diagrams/route.svg)

---

## 2. Situation

| | Before | After |
|---|---|---|
| Nodes | 1 control plane + 4 workers | 1 control plane + 2 workers |
| RAM in use / capacity | ~166 / 310 GiB (54 %) | ~166 / 186 GiB (**89 %**) until load is reduced |
| Nodes that hold data | 4 (the control plane is excluded on purpose) | **2** |
| Replicas per volume | 3 | **2** |
| Kubernetes | 1.30 | API server 1.33, kubelets 1.30 |
| Storage (Longhorn) | 1.5 | 1.8 |
| Tenants | five teams share the cluster, by namespace | same |

Other facts that shape every decision:

- **Single control plane.** While it is upgraded, the Kubernetes API does not answer for a few minutes. Running pods keep running, but nothing new is scheduled.
- **No kube-proxy.** Cilium implements Services with eBPF (`kubeProxyReplacement`). Having kube-proxy and Cilium both program Services can break traffic.
- **GitOps for workloads.** Argo CD with self-heal reverts manual changes, so any load reduction must go through Git.
- **About 70 volumes** in Longhorn. The storage control plane cannot be downgraded.
- **Backups:** Velero to object storage. Volumes weekly, cluster configuration daily. **A restore had never been tested.**

![Topology before and after](diagrams/topology.svg)

## 3. Constraints

1. **Hardware is reassigned, not added.** There is no spare server for a blue/green cluster, a surge node or a new node pool.
2. **Version floor.** The new gateway controller supports Kubernetes 1.33 to 1.36 only. The storage layer must reach 1.8 before Kubernetes leaves 1.30, because 1.5 is not tested beyond it.
3. **One minor at a time.** kubeadm (like GKE, EKS and AKS) cannot skip control-plane minors: 1.30 → 1.33 is three upgrades.
4. **Shared cluster.** Every cluster-scoped change (CRDs, CNI, storage, ingress) affects five teams and must be announced.
5. **Operator access.** Only one person has SSH to the control-plane node.

---

## 4. Analysis

### 4.1 Counting exposure, not steps

The useful question is not "how many steps" but **how many times each plan leaves data with fewer copies than normal**.

| | A · upgrade first, then shrink | **B · shrink first, then upgrade (chosen)** |
|---|---|---|
| Drains | 3 versions × 5 nodes = 15, plus 2 for the shrink | **2** |
| Replicas during upgrades | 3, on 5 nodes | 2, on 3 nodes |
| Kubelets at the end | 1.33 | 1.30 (skew of 3) |
| SSH needed on | 5 nodes | the control-plane node only |
| Next upgrade | normal order | **kubelets first**, then control plane |

Option A looks safer because it runs with more copies. But it multiplies the number of risky moments and it needs hands on every node. Option B concentrates the risk in two planned drains, with the data moved out first.

### 4.2 The standards that make option B possible

- **Version skew policy.** The kubelet may be up to **three minors older** than the API server (since Kubernetes 1.28; it was two before), never newer. kube-controller-manager and kube-scheduler may lag by one, and kubeadm upgrades them together with the API server. kubectl must be within ±1, so operators use their own kubectl ≥1.32, not the one on the node.

  ![API server versus kubelet skew](diagrams/version-skew.svg)

- **Release cadence and support.** About three minors a year, with ~14 months of patches each. Kubernetes 1.33 is already out of support, so the next phase (1.35+) is not optional.
- **Deprecated APIs.** Before each step, check `apiserver_requested_deprecated_apis`. It was empty here.
- **Disruption budgets.** A PodDisruptionBudget with `minAvailable: 1` on a single replica blocks every drain. Two tenants had exactly that, and their owners had to fix it in Git before the shrink.
- **Pod QoS under memory pressure.** A node short of memory evicts BestEffort pods first. Hundreds of pods without requests or limits, on nodes at 89 % memory, means the platform has no say in who dies first.

  ![Eviction order under memory pressure](diagrams/qos-eviction.svg)

### 4.3 Drain versus evacuate

`cordon` stops new pods from landing on a node. `drain` evicts its pods. **Neither moves data.** Longhorn's own eviction (`evictionRequested`) moves the replicas. The written plan drained first. Reversed, a new copy exists before the old one disappears, and volumes never drop below two copies.

![Drain first versus evacuate first](diagrams/evict-vs-drain.svg)

### 4.4 Where this architecture sits

![Three control-plane and storage topologies](diagrams/architectures.svg)

The case lives in topology A. The long-term recommendations move it towards B (three control-plane nodes, so etcd keeps quorum while one is upgraded) or C (storage outside the cluster, so drains stop being a data event).

### 4.5 Strategies the industry uses, and why not here

![Upgrade strategies by extra hardware and data exposure](diagrams/strategies.svg)

| Strategy | How it works | Why not here |
|---|---|---|
| Full in-place | Control plane first, then drain, upgrade and uncordon each node | 15 drains at two replicas (option A) |
| Surge | Add a node at the new version, move load, remove an old one | No spare hardware; storage would rebuild onto the new node |
| Blue/green node pool | New pool, move everything, delete the old one | No spare hardware |
| Immutable replacement | Nodes are replaced from an image (Cluster API, Talos) | The cluster is hand-built with kubeadm |
| Blue/green cluster | New cluster, GitOps redeploys, switch traffic | No spare hardware |
| **Control plane only** | Upgrade the control plane, keep kubelets inside the skew | **Chosen:** no hardware, no drains; pays back later |

Whatever the strategy, none of them skips control-plane minors.

---

## 5. Decision

Recorded as [ADR 0001 · Migrate before upgrading](decisions/0001-migrate-before-upgrading.md).

**What it costs**

- Kubelets end three minors behind. The next upgrade has to move kubelets first, with drains at two replicas, one node at a time and with data evacuated before each drain.
- Container runtime, certificate manager and ingress controller stay on unpatched versions until then. They were tested against the target version and kept on purpose ("if it does not need to change to keep working, it does not change").
- The cluster runs without N-1 tolerance until a fourth node is approved. That recommendation is documented with the numbers above.

---

## 6. Validation before production: the rehearsal

Four questions could not be answered from documentation alone. They were turned into a rehearsal with yes/no answers, on a disposable kind cluster with the same shape as production: one control plane, two workers, nodes on 1.30, **no kube-proxy** and Cilium in replacement mode. Only the control plane moved: 1.30 → 1.31 → 1.32 → 1.33.

| Question | Answer |
|---|---|
| Does `kubeadm upgrade apply` accept the control-plane node's own kubelet staying on 1.30? | **Yes**, at all three steps. A restarted 1.30 kubelet also boots with the config written by kubeadm 1.33 (lenient decoding of one unknown field). So the control-plane node is not drained either. |
| Does installing the newer kubeadm package pull the kubelet package with it? | **No.** The `.deb` only depends on `cri-tools`. |
| Does kubeadm bring kube-proxy back on a cluster without it? | **On 1.31, no**: it skips the addon when its ConfigMap is missing. **On 1.32, yes**: DaemonSet, ConfigMap, ServiceAccount, Role, RoleBinding and ClusterRoleBinding all come back. With `--skip-phases=addon/kube-proxy` nothing is created. |
| Do workloads keep working with API server 1.33 and kubelets 1.30? | **Yes.** Nodes Ready, a new pod reaches a Service by DNS, `exec` and `logs` work, and Cilium sees every node. |

![What kubeadm upgrade apply touches](diagrams/kubeadm-phases.svg)

The rehearsal is published as a reproducible [lab](../../labs/kubeadm-cp-only-upgrade.md). Its limits are written down too: no Longhorn (it needs iSCSI), and a different container runtime version.

---

## 7. Audit findings

Each finding is a **pattern** that shows up in other projects, not only a fix.

| # | Pattern | What would have happened | Severity | Correction |
|---|---|---|---|---|
| F1 | **A tool's default re-applies something you removed on purpose** | `kubeadm upgrade apply` ≥1.32 reinstalls kube-proxy next to Cilium | High | `--skip-phases=addon/kube-proxy` on every step from 1.32; post-step check that the DaemonSet and ConfigMap are absent |
| F2 | **The vendor manifest overwrites a local setting** | The official Longhorn manifest ships its StorageClass ConfigMap with 3 replicas. After the shrink, every storage upgrade would create new volumes that ask for 3 replicas and stay degraded on 2 data nodes | High | Patch the downloaded manifest to 2 before applying; change the ConfigMap, not the StorageClass, which the manager rewrites |
| F3 | **Moving compute before moving data** | Drain before replica eviction left volumes on one copy during rebuild | High | Evacuate replicas, wait for zero on the node, then drain |
| F4 | **The backup does not cover what the change touches** | Pre-change backup covered 4 of the 7 namespaces with volumes | High | One backup command for all namespaces with volumes, reused in every window |
| F5 | **The backup lives next to what it protects** | The etcd snapshot was written to the etcd disk | Medium | Copy it off the node before the window starts |
| F6 | **No rollback procedure for the riskiest step** | No written etcd restore | Medium | kubeadm's own backup copies first, `etcdutl snapshot restore` as last resort, both in the runbook |
| F7 | **Client tooling outside the skew** | kubectl on the node stays on 1.30 against an API server on 1.33 | Low | Operators use their own kubectl ≥1.32 |

A finding without a pattern: **a backup that has never been restored is a hypothesis.** The test restore is the first item before the first window.

---

## 8. Execution

Five kinds of maintenance window, each on its own day. Full procedures: [runbooks](../../runbooks/README.md).

| Window | What changes | Expected impact | Duration (measured or estimated) |
|---|---|---|---|
| **M** · scale-in | 2 nodes leave; replicas 3 → 2 | seconds (ingress controller rescheduled) | half a day with data evacuation |
| **L1–L3** · storage | Longhorn 1.6, 1.7, 1.8, one per window, live engine upgrade | none | ~25 min each (10 min upgrade + 14 min backup, measured on 1.4→1.5) |
| **K1–K3** · control plane | API server 1.31, 1.32, 1.33 | API unavailable for minutes; pods keep running | ~30 min each |
| **P** · new data path | Gateway API CRDs, ingress controller, new gateway | seconds | ~1 h |

**Go / no-go, common to every window:** announced to tenants, a baseline snapshot of the cluster state saved off-cluster, all volumes healthy, a fresh backup completed for every namespace with data, an etcd snapshot copied off the node (M and K), and two people (one executes, one reads and ticks). [Checklist](../../runbooks/go-no-go-window.md).

**Abort when:** a volume becomes faulted, a node is NotReady for more than 5 minutes, kube-proxy appears, GitOps reports drift in something untouched, or any node goes above 90 % memory.

---

## 9. A method you can reuse

1. **Measure, do not remember.** Every number in this report came from the cluster, an official compatibility matrix, a vendor manifest or a package index, on the day it was used.
2. **Count exposure, not steps.** Compare plans by how many times they reduce redundancy, and for how long.
3. **Turn unknowns into a rehearsal with yes/no questions.** Copy the shape that matters (no kube-proxy, single control plane), not the whole system.
4. **Look for defaults that undo your choices.** Upgraders, vendor manifests and Helm charts re-apply their defaults. List every deliberate deviation from upstream and check that each step preserves it.
5. **One document to understand, one to execute.** The reasoning lives in design documents and ADRs. Operators execute a runbook with gates, checks and rollback per step.
6. **Write the price down.** Every shortcut (skew, unpatched components, no N-1) gets an owner and a date in a version log.

**Checklist for your own cluster**

- [ ] Which components did you deliberately remove or replace (kube-proxy, CoreDNS, default StorageClass)? Will the upgrader put them back?
- [ ] What replica count does your storage run with, and what happens to it during a drain?
- [ ] Does your backup cover every namespace with persistent data? When did you last restore it?
- [ ] How many minors behind are your kubelets, and how many does your next step allow?
- [ ] Can the remaining nodes absorb the load of one failed node?
- [ ] Is there a written, rehearsed rollback for the control plane?

---

## Appendix A · Day-2 numbers that matter after the change

| Asset | Backup | RPO | RTO |
|---|---|---|---|
| Cluster configuration | daily backup + Git | 1 day (Git: 0) | GitOps resync |
| Workload volumes | weekly + one before each window | **up to 7 days** | **unknown until a restore is tested** |
| etcd | snapshot in each window | since last window | minutes, if the snapshot is off the node |

Replicas are availability, not backup: a deletion or corruption replicates instantly. The 3-2-1 rule (three copies, two media, one off-site) applies to the backup target too.

## Appendix B · Where the backups land

During the change, Velero wrote to **a single MinIO server in a virtual machine**. The plan fixed
what was backed up (F4) and where the etcd snapshot went (F5), but not where the backups land.
Three problems remain, and none of them is about MinIO's quality:

1. **Unmaintained software in the recovery path.** The MinIO community repository says "no longer
   maintained" and was archived in April 2026. Its last release is from October 2025. The code is
   still AGPL-3.0, but security fixes have stopped, and the vendor now points to AIStor (a free
   single-node edition and a commercial distributed one).
2. **One copy.** The cluster replicates its volumes; the backup lives on one server and one set of
   disks.
3. **An unknown failure domain.** A virtual machine runs on a hypervisor. If that hypervisor, its
   storage or its admin credentials are shared with the cluster, one incident reaches both.

![Where the backups land](diagrams/backup-architecture.svg)

**What good looks like**

| Property | Why | How |
|---|---|---|
| Own hardware | The backup must survive the loss of the cluster and of the virtualization layer | A dedicated NAS or small server, not a VM on the platform it protects |
| Maintained S3 | Velero speaks S3; the store must still receive security fixes | SeaweedFS, Garage, a NAS's own S3 service, Ceph RGW where Ceph already runs, or a cloud bucket |
| Versioned bucket, lifecycle expiry | An overwrite or a deletion stays recoverable; old versions are cleaned by policy | Bucket versioning plus expiry of noncurrent versions |
| A second copy Velero never writes | Velero's documentation states it does not support immutability on its own bucket: it rewrites backup metadata after the upload | A copy job (for example `rclone copy`, which never deletes) to an off-site bucket with object lock in governance mode |
| Separate credentials | A leaked Velero key or a mistake with it must not reach the second copy | The copy job holds the only key to the second copy |
| Measured restore | RPO and RTO are numbers only after a restore | A monthly restore into a scratch namespace ([runbook](../../runbooks/velero-coverage-restore-test-and-move.md)) |
| Alerts, not reminders | A schedule that silently fails is found during the disaster | Alert when `velero_backup_last_successful_timestamp` is older than the interval plus a margin |

**Options for the primary store** (state on 2026-12-10)

| Option | Licence | Fits | Watch out |
|---|---|---|---|
| SeaweedFS | Apache-2.0 | One box to many; S3 with versioning, lifecycle expiry and object lock, plus a filer | No S3 bucket-replication API: the second copy is a copy job or its own filer sync |
| Garage | AGPL-3.0 | Small geo-distributed clusters on modest hardware | Smaller S3 feature set: check versioning and object lock against your needs |
| RustFS | Apache-2.0 | MinIO-compatible behaviour | Young project: rehearse before trusting it with backups |
| NAS S3 service | Vendor | Dedicated hardware with a support contract | Check versioning and object lock in the vendor's documentation |
| Ceph RGW | LGPL | When Ceph already runs | Too much to operate only for an S3 endpoint |
| AIStor Free | Proprietary, free licence | Staying on MinIO's code line, single node | Licence terms and no distributed mode |
| Cloud object storage | Provider | The off-site copy | Egress cost when you restore |

**Rehearsed:** Velero 1.19.0 with the AWS plugin 1.15.0 against SeaweedFS 4.57, in a disposable
kind cluster ([lab](../../labs/velero-seaweedfs-restore.md)). A namespace with 64 MiB on a volume
was backed up in 7 s, restored into a scratch namespace in 9 s while the original
kept running, deleted, and restored in 9 s, with its checksum verified each time.

**Moving away from the old store** does not mean copying its bucket: add the new location, make it
the default, set the old one to `ReadOnly` and retire it when its last backup expires
([runbook](../../runbooks/velero-coverage-restore-test-and-move.md#3-move-to-a-new-object-store-without-losing-history)).

## Appendix C · Public incidents with the same shape

- **Reddit, March 2023.** An upgrade to Kubernetes 1.24 took a large part of the site down for about five hours. The CNI configuration depended on the `node-role.kubernetes.io/master` label, which that version stopped setting. Same boundary as F1: Kubernetes upgrade versus CNI.
- **GitLab.com, January 2017.** After an accidental deletion on the primary database, several backup mechanisms turned out not to work, and hours of data were lost. Same lesson as F4 and the untested restore.
- **Atlassian, April 2022.** A maintenance script deleted customer sites because it used the wrong identifiers, and recovery took up to two weeks. Same lesson as the per-volume canary: limit the blast radius of every automated step.

## Appendix D · Further reading

- Kubernetes: [Version Skew Policy](https://kubernetes.io/releases/version-skew-policy/), [Upgrading kubeadm clusters](https://kubernetes.io/docs/tasks/administer-cluster/kubeadm/kubeadm-upgrade/), [Disruptions](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/), [Node-pressure eviction](https://kubernetes.io/docs/concepts/scheduling-eviction/node-pressure-eviction/)
- Longhorn: [Node maintenance and Kubernetes upgrade guide](https://longhorn.io/docs/1.8.2/maintenance/maintenance/)
- Cilium: [Kubernetes without kube-proxy](https://docs.cilium.io/en/stable/network/kubernetes/kubeproxy-free/)
- Google: [Site Reliability Engineering](https://sre.google/sre-book/table-of-contents/)
- Velero: [Backup reference, "Cannot support backup data immutability"](https://velero.io/docs/v1.19/backup-reference/), [File system backup](https://velero.io/docs/v1.19/file-system-backup/), [issue #8686](https://github.com/velero-io/velero/issues/8686)
- SeaweedFS: [S3 Object Lock and Retention](https://github.com/seaweedfs/seaweedfs/wiki/S3-Object-Lock-and-Retention), [S3 API support](https://github.com/seaweedfs/seaweedfs/wiki/Amazon-S3-API)
- MinIO: [community repository notice](https://github.com/minio/minio)

## Glossary

| Term | Meaning |
|---|---|
| Control plane | etcd, API server, controller manager and scheduler; here, one node |
| Kubelet | The agent on every node that runs pods |
| Version skew | Allowed difference in minor versions between components; kubelet up to −3 |
| Cordon / drain | Stop new pods on a node / evict its pods |
| Replica eviction | Moving a volume's replicas off a node (storage-level, not pod-level) |
| N-1 | Ability to keep running all workloads when one node fails |
| PDB | PodDisruptionBudget: how many pods of a group may be down at once |
| RPO / RTO | How much data you can lose / how long recovery takes |
| Go / no-go | Closed checklist that decides whether a window starts |
| ADR | Architecture Decision Record: one decision, its context and its consequences |
