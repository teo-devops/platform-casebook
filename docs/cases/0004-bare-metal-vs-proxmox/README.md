# Case 0004 · Same eight servers, two control models: reconciled Kubernetes for shared services, self-service VMs for projects

**Who this is for:** heads of platform, platform engineers and admins who run their own servers and must decide what goes on bare-metal Kubernetes and what goes on a hypervisor; also developers who want to know why they get a namespace in one place and a whole cluster in the other.
**What you need first:** basic Kubernetes vocabulary (cluster, namespace, pod) and knowing what a virtual machine is. GitOps, reconciliation and the rest are explained where they first appear and in the [glossary](#glossary).

**Type:** architecture review of a running platform, written by its admin · **Stack:** kubeadm, Cilium (no kube-proxy), Longhorn, MetalLB, ingress-nginx, Argo CD on one side; Proxmox VE 9, ZFS, Terraform (`bpg/proxmox`), Ansible, k3s, GitLab CI on the other · **Outcome:** 8 identical servers split 5 / 3 between the two models; 9 findings, 4 of them in the self-service side; a rebalance to 3 / 5 planned that raises assignable VM memory from ~130 to ~215 GiB.

Training handout with all diagrams: [guide.html](guide.html).

!!! tip "Read next"
    **Blog posts from this case:**
    [Bare metal or Proxmox is the wrong question](../../blog/posts/0004-who-changes-what.md)

    **Related cases:** [0001 · Shrinking the shared cluster from five servers to three](../0001-scale-in-and-cp-only-upgrade/README.md), the Kubernetes half of the rebalance · [0002 · Making Kubernetes backups restorable](../0002-backup-target-and-restore/README.md)

---

## 1. Executive summary

One team ran eight identical servers. Five became a **shared, bare-metal Kubernetes cluster** where long-lived services run, each one deployed by **Argo CD** from its own Git repository. Three became a **Proxmox VE cluster** where developers request VMs and small k3s clusters by **merge request**, and **Terraform and Ansible**, run by CI, build them. The workloads on both sides are mostly the same kind of software: *data space* deployments, which are connectors, a catalogue, an identity wallet and their usual companions (Keycloak, Vault, PostgreSQL, observability).

After a year of running both, the admin's conclusion is that **"bare metal or Proxmox" is the wrong question**. The useful question is **who needs to change what, and how far a mistake travels**. A namespace can be handed to a team safely because a reconciler keeps it inside its fence. A Kubernetes version, a CRD or an ingress controller cannot: they are shared by every team on the cluster. When a project needs to change those, it needs its own cluster, and a hypervisor with self-service is the cheapest way to give it one.

![Same hardware, two control models: on the left Argo CD reconciles a shared cluster from Git; on the right a reviewed request becomes VMs and k3s clusters through Terraform and Ansible run by CI](diagrams/two-control-models.svg)

- **The risk:** putting everything on one model. All on the shared cluster blocks projects on the slowest common denominator (the cluster stayed on Kubernetes 1.30 while a component that a project needed required 1.32). All on VMs gives every project an unmaintained cluster nobody upgrades.
- **The decision:** split by blast radius. Shared, long-lived services go to the reconciled cluster; anything a project must change at cluster scope goes to its own VM or k3s cluster on Proxmox ([ADR](decisions/0001-split-by-who-changes-what.md)).
- **What was validated:** both control loops were exercised on real changes: Argo CD reverted manual edits (`selfHeal`) and rejected objects outside a workload's fence; the Proxmox pipeline built clusters whose nodes landed on three different servers, each replicated to a fourth position.
- **What the audit corrected:** 9 patterns ([section 7](#7-audit-findings)). The two most serious: the shared cluster's isolation exists **only at deploy time**, and on the Proxmox side **renaming a request file destroys the VM and its disk**.
- **Residual risk, accepted and written down:** no NetworkPolicies on the shared cluster yet; standalone VMs are not replicated; the drift check of the Terraform side is not scheduled.

---

## 2. Situation

Every server is the same: a 16-core, 32-thread desktop-class CPU, 62 GiB of usable memory, one NVMe disk of 894 GB with no RAID, and one 1 GbE link in use (the 10 GbE port has no cable). Figures measured on 7 December 2026.

| | Shared Kubernetes | Proxmox VE |
|---|---|---|
| Servers | 5: `cp-1`, `worker-1` to `worker-4` | 3: `pve-1` to `pve-3` |
| Threads / memory | 160 / 310 GiB | 96 / 186 GiB |
| Memory in use | 162 GiB (52 %); one worker has 87 % of its memory committed as limits | 113 GiB (61 %); one host at 54 of 62 GiB, with 56 GiB assigned to VMs |
| What runs there | 4 workloads, 377 pods | 9 requests: VMs and k3s clusters for 5 teams |
| Storage | Longhorn on the workers' NVMe, 1,042 of 3,512 GiB used; nothing on the control plane | ZFS `rpool` per host, asynchronous replication between hosts |
| Unit a team receives | A namespace | A VM, or a k3s cluster of 3 or more VMs |
| Who changes it | The team, by merge request to its own repo; Argo CD applies | The developer, by merge request to the request repo; another person merges; CI applies |
| Kubernetes version | 1.30.6 | 1.31 (general clusters) or 1.33 (data space clusters), chosen per cluster family |
| Built with | kubeadm and templated shell scripts | Terraform module `vm`, Ansible roles, GitLab CI |

![Capacity before and after moving two servers from Kubernetes to Proxmox](diagrams/capacity-rebalance.svg)

## 3. Constraints

1. **The hardware is fixed.** No new servers this year. Capacity can only move between the two sides.
2. **Memory is the limit, not CPU.** Both sides run out of memory first: Java services, Keycloak and search engines are the heaviest tenants, and most pods did not declare memory requests.
3. **One network link per server, at 1 GbE.** Replicated storage (Longhorn on one side, ZFS replication and corosync on the other) shares it with application traffic.
4. **No managed services.** No cloud load balancer, no managed database, no managed Kubernetes: everything is the team's to run.
5. **A small team.** One admin owns both clusters. Every recurring task must be either automated or handed to the people who need it.
6. **Projects come and go.** Most data space projects live for months, not years, and each one wants to try a different version of the same stack.

---

## 4. Analysis

### 4.1 Three concepts the comparison depends on

| Concept | What it means | Where it lives here |
|---|---|---|
| **Reconciliation** | A controller compares the desired state (Git) with the live state, continuously, and corrects the difference. The [OpenGitOps principles](https://opengitops.dev/) call this "continuously reconciled". | Argo CD, every 3 minutes by default, plus a webhook on push |
| **Push-based apply** | A pipeline computes a plan and applies it once, when a change is merged. Between runs, nothing looks. | Terraform and Ansible in GitLab CI |
| **Blast radius** | How many people a mistake affects, and for how long. | One namespace, one project's VMs, every tenant of a shared cluster, or every VM on a host |

![Who may change what, ordered by blast radius: namespace contents, own VM or cluster, shared cluster scope, hypervisor and network](diagrams/blast-radius-ladder.svg)

### 4.2 The two sides, compared by exposure

Exposure here means **what one mistake can reach** and **how long it stays wrong before someone notices**.

| Dimension | Shared Kubernetes on bare metal | Proxmox VE with self-service |
|---|---|---|
| Unit of autonomy | A namespace. The team owns what is inside, nothing around it. | A VM or a whole cluster. The developer is cluster-admin inside it. |
| Versions a project can choose | Only the cluster's. One project that needs a newer API waits for every other tenant. | Any version in the catalogue; data space clusters were on 1.33 while the shared cluster was on 1.30. |
| How drift is handled | Continuously reverted by Argo CD (`selfHeal`). A `kubectl edit` disappears within minutes. | Not handled between merges. Manual changes inside a VM survive until the next apply, and the drift job is not scheduled. |
| Isolation between teams | At deploy time only: an AppProject restricts what Argo CD accepts, but the controller applies with cluster-admin, and there are no NetworkPolicies. | Hard: separate VMs, separate kernels, one Proxmox pool per owner with its own permissions. |
| Shared pieces that fail silently | One ingress controller for every tenant: two workloads publishing the same path collide, and nginx picks one by age without an error. | Request files: renaming one is read by Terraform as "destroy this VM and create another". |
| Overhead per project | Near zero: a namespace and two small YAML files in the control repo. | A full control plane per cluster (4 to 8 GiB) and a guest OS per VM to patch. |
| Storage resilience | Longhorn replicas across workers, synchronous. | ZFS replication every few minutes, asynchronous; only clusters are replicated, standalone VMs are not. |
| Who upgrades what | The admin upgrades one cluster for everyone; upgrades are rare and expensive ([case 0001](../0001-scale-in-and-cp-only-upgrade/README.md)). | Each project's cluster is disposable: recreate it at a new version rather than upgrade it. Nobody owns long-lived upgrades. |
| Time to first environment | Minutes after the merge, once the namespace's secrets exist. | Minutes after the merge: plan, apply, Ansible configure, kubeconfig delivered. |
| Typical failure mode | Noisy neighbour: one workload without memory limits pressures a node shared with everyone. | Over-commit: one host with more memory assigned to VMs than it has. |

### 4.3 Where CI/CD, GitOps, Terraform and Ansible each fit

The two sides use different tools because they answer different questions, not because one set is better.

- **Argo CD** answers *"is the cluster still what Git says?"*, forever. It fits objects that live inside a running Kubernetes API, where a controller can watch them. One rule kept it simple: **1 workload = 1 namespace = 1 AppProject = 1 Application = 1 repository**, with flat Applications rather than an ApplicationSet, because the workloads are heterogeneous.
- **Terraform** answers *"what must exist?"* for things outside Kubernetes: VMs, disks, replication jobs. It computes a plan that a reviewer can read before anything changes. It does not watch afterwards.
- **Ansible** answers *"how must it be configured inside?"*: k3s, users, keys, kubeconfig. It runs after Terraform, from inventory that Terraform's outputs generate.
- **GitLab CI** is the only place where Terraform and Ansible run. A laptop never applies: the state lives in GitLab's HTTP backend, the credentials live in CI variables.

The flow on the self-service side is therefore **GitOps by convention, not by controller**: Git is the source of truth and every change is a merge request, but convergence happens once per merge. That is a legitimate design, and it is how most infrastructure-as-code pipelines work, but it must be named, because it gives none of the drift guarantees that the word "GitOps" makes people expect.

### 4.4 What the industry does, and why not here

- **One big multi-tenant cluster with hard tenancy** (namespaces plus NetworkPolicies, quotas, admission policies, [Capsule](https://projectcapsule.dev/) or the [Kubernetes multi-tenancy guidance](https://kubernetes.io/docs/concepts/security/multi-tenancy/)). Gives isolation, still not per-project versions or CRDs.
- **Virtual clusters** ([vCluster](https://www.vcluster.com/docs)): a control plane per tenant inside the shared cluster. Gives per-project API versions and CRDs without VMs. A strong candidate for the next iteration; not adopted because the shared cluster was itself too far behind to host them comfortably.
- **Cluster API on Proxmox**: clusters as Kubernetes objects, reconciled. Would bring a controller to the VM side. More moving parts than a team of one could maintain this year.
- **Crossplane or a Terraform controller** (reconciled infrastructure): same promise, same cost.

---

## 5. Decision

Recorded as [ADR 0001 · Split the fleet by who needs to change what](decisions/0001-split-by-who-changes-what.md).

**What it costs**

- Two stacks to know, patch and back up instead of one: Kubernetes plus Proxmox, Argo CD plus Terraform and Ansible.
- Overhead on the Proxmox side: every k3s cluster spends a control plane's memory, and every VM is a guest OS someone must patch.
- Capacity cannot flow freely between the sides: moving a server is a project of its own (the planned rebalance needs a drain, an OS reinstall and a cluster join).
- Two vocabularies for "how do I deploy": an Application on one side, a request file on the other.

---

## 6. Validation before production

| Question | Answer |
|---|---|
| Does the shared cluster revert a manual change? | Yes. A manual edit to a managed object disappeared at the next reconciliation (`selfHeal`). |
| Does Argo CD refuse an object outside a workload's fence? | Yes. A `Namespace`, `Role` or `RoleBinding` in a workload repo, or a namespace other than the project's, makes the sync fail. |
| Does that fence hold at runtime? | **No.** The controller applies with cluster-admin and no NetworkPolicy exists: every pod can reach every other pod. Written down as a known limit. |
| Does a k3s cluster survive the loss of one Proxmox host? | By design yes for data space clusters (3 or more VMs on 3 hosts, each replicated to a different host); the placement was checked on real plans. A host failure has not been rehearsed. |
| Does deleting a replicated VM leave the target host clean? | It did not at first: Proxmox left the replica volumes behind, and the next VM with the same id replicated against them and failed 4,191 times without an alert. Fixed in the Terraform module; a new replication now refuses to start if old volumes exist. |
| Can a developer get a cluster without the admin? | Yes: request file, merge request, another person merges, CI applies and configures. The admin is only needed for credentials and pools. |

Limits: a full host failure on the Proxmox side and a node failure under load on the shared cluster were not rehearsed for this review; the rebalance in section 8 is planned, not executed.

---

## 7. Audit findings

| # | Pattern | What would have happened | Severity | Correction |
|---|---|---|---|---|
| F1 | Deploy-time isolation presented as tenant isolation | A compromised or buggy workload reaches every other workload and the GitOps controller's namespace | High | Say it in the docs; next iteration adds default-deny NetworkPolicies, then controller impersonation once it leaves beta |
| F2 | The file name is the resource identity | Renaming a request file destroys a VM and its disk, and the plan shows it only as one more line | High | Plan summary read on every merge request; a `destroy` the author did not ask for blocks the merge |
| F3 | A shared cluster pinned to the oldest tenant's needs | Projects that need a newer API either wait a quarter or bypass the platform | High | Projects that need cluster-scoped changes get their own cluster; the shared one is upgraded on its own schedule ([case 0001](../0001-scale-in-and-cp-only-upgrade/README.md)) |
| F4 | One shared ingress, path-based routing | Two tenants publish the same path; one silently wins and nobody gets an error | Medium | Every workload lives under its own path prefix, checked in the workload repo's gate |
| F5 | "GitOps" used for a push pipeline | People assume drift is corrected; a manual change inside a VM stays forever | Medium | Name the side "infrastructure as code by merge request"; schedule the drift job |
| F6 | Replication cleanup left to the hypervisor | Old replica volumes make the next VM's replication fail silently for weeks | Medium | Destroy cleans the target host; create refuses to start over leftovers |
| F7 | Over-commit on one host while others have room | One host hit 56 GiB assigned on 62 GiB physical; the next VM placed there would push it into swap | Medium | Closed size catalogue so capacity is a sum; placement shown in the plan; rebalance planned |
| F8 | Standalone VMs without replication | A host failure loses whatever ran only there, including the monitoring VM | Low | Anything that must survive a host runs in a cluster; standalone VMs are documented as disposable |
| F9 | Pods without memory requests on a shared node | The scheduler packs a node it believes is empty; one tenant's spike evicts another | Low | Requests and limits required in the workload gate before Argo CD accepts it |

---

## 8. Execution

What the split looks like in daily work, and the planned rebalance.

**A new shared service** (Kubernetes side): the team prepares its repo (fixed image tags, no cluster-scoped objects, its own path prefix, requests and limits); the admin adds one AppProject and one Application to the control repo by merge request; Argo CD syncs; the team creates its secrets once, because no secret is stored in Git, encrypted or not.

**A new project environment** (Proxmox side): the developer runs the request wizard, which writes one YAML file inside the developer's VMID and IP range; `check` validates it without credentials; the merge request shows a read-only plan; another person merges; CI runs plan, apply, Ansible configure and known-hosts; the developer fetches the kubeconfig.

**The planned rebalance**, in two halves:

1. Kubernetes half, [case 0001](../0001-scale-in-and-cp-only-upgrade/README.md): reduce load, evacuate Longhorn replicas from `worker-3` and `worker-4`, drain them, remove them, drop Longhorn to two replicas.
2. Proxmox half: reinstall both servers with Proxmox VE, verify the hardware matches (NIC, disk), join them to the cluster, extend replication. Quorum grows from 3 votes to 5 and tolerates two failures instead of one.

**Abort criteria:** memory on the remaining Kubernetes workers above 85 % after load reduction; any Longhorn volume not healthy with two replicas; hardware of the moved servers not matching the existing hosts. **Rollback:** before the reinstall, rejoin the workers with `kubeadm join`; after it, the servers stay outside both clusters until fixed.

---

## 9. A method you can reuse

1. **List the changes your users ask for**, not the workloads they run: deploy a new version, add a CRD, change the Kubernetes version, open a port, get more memory.
2. **Place each change on the blast-radius ladder**: inside one namespace, inside one project's environment, across a shared cluster, across hosts.
3. **Hand out autonomy up to the rung where a mistake stays inside one team.** Above that rung, the change is the admin's.
4. **If a project needs a rung it cannot have on the shared cluster, give it its own cluster**, on a hypervisor or as a virtual cluster, instead of raising its permissions on the shared one.
5. **Choose the control loop by where the object lives:** a reconciler for objects inside a Kubernetes API; a reviewed plan, applied by CI, for objects outside it.
6. **Name what each loop does not do.** A push pipeline does not correct drift; an AppProject does not isolate at runtime.
7. **Make capacity a sum.** A closed size catalogue on the VM side, requests and limits on the Kubernetes side.

**Checklist for your own platform**

- [ ] Every tenant on the shared cluster has its own namespace, its own path prefix and declared memory requests.
- [ ] You can say, for each isolation boundary, whether it holds at deploy time, at runtime, or both.
- [ ] No one applies infrastructure from a laptop; state is remote, credentials are in CI.
- [ ] Every merge request that touches infrastructure shows a plan, and someone other than the author merges it.
- [ ] A rename in your request repository cannot destroy anything without a human reading the word `destroy`.
- [ ] A drift check runs on a schedule for everything that is not continuously reconciled.
- [ ] You know which VMs and volumes survive a host failure, and the list is written down.
- [ ] You know the Kubernetes version of every cluster you run, and who will upgrade each one.

---

## Appendix A · Day-2 numbers that matter

| Number | Shared Kubernetes | Proxmox VE |
|---|---|---|
| Memory headroom today | ~48 % across 5 servers | ~26 GiB unassigned of ~130 assignable |
| After the rebalance | ~11 % across 3 servers before load reduction | ~110 GiB unassigned of ~215 assignable |
| Failures tolerated | 1 worker (Longhorn at 2 replicas after the change) | 1 host today, 2 after the rebalance |
| Recovery point for data | Volume backups weekly ([case 0002](../0002-backup-target-and-restore/README.md)) | Replication every few minutes for clusters; none for standalone VMs |

## Appendix B · Further reading

- [OpenGitOps principles](https://opengitops.dev/): declarative, versioned, pulled automatically, continuously reconciled.
- Argo CD documentation: [projects](https://argo-cd.readthedocs.io/en/stable/user-guide/projects/), [automated sync, prune and self-heal](https://argo-cd.readthedocs.io/en/stable/user-guide/auto_sync/), [reconciliation timeout](https://argo-cd.readthedocs.io/en/stable/faq/#how-often-does-argo-cd-check-for-changes-to-my-git-or-helm-repository).
- Kubernetes documentation: [multi-tenancy](https://kubernetes.io/docs/concepts/security/multi-tenancy/), [network policies](https://kubernetes.io/docs/concepts/services-networking/network-policies/), [version skew policy](https://kubernetes.io/releases/version-skew-policy/).
- Proxmox VE documentation: [storage replication](https://pve.proxmox.com/wiki/Storage_Replication), [cluster manager and quorum](https://pve.proxmox.com/wiki/Cluster_Manager), [user management and pools](https://pve.proxmox.com/wiki/User_Management).
- Terraform provider [`bpg/proxmox`](https://registry.terraform.io/providers/bpg/proxmox/latest/docs) and the Terraform documentation on [plan](https://developer.hashicorp.com/terraform/cli/commands/plan) and [`moved` blocks](https://developer.hashicorp.com/terraform/language/moved).
- [vCluster documentation](https://www.vcluster.com/docs), for virtual clusters as the alternative to VMs.

## Glossary

| Term | Meaning |
|---|---|
| Bare-metal Kubernetes | Kubernetes installed directly on physical servers, without a hypervisor in between. |
| Hypervisor | Software that runs virtual machines on a physical server; here, Proxmox VE. |
| Proxmox VE | An open-source virtualisation platform based on Debian, KVM and LXC, with clustering and ZFS support. |
| k3s | A lightweight Kubernetes distribution, used here for project clusters inside VMs. |
| GitOps | Running a system from declarations in Git that a software agent pulls and continuously reconciles. |
| Reconciliation | Comparing desired and live state and correcting the difference, repeatedly. |
| Drift | A difference between the live state and what Git declares, usually from a manual change. |
| Argo CD | A Kubernetes controller that implements GitOps for Kubernetes objects. |
| AppProject | An Argo CD object that restricts which repositories, namespaces and kinds an application may use. |
| Self-heal | Argo CD's option to revert live changes that differ from Git. |
| Terraform | A tool that plans and applies changes to infrastructure declared in code. |
| Ansible | A tool that configures machines over SSH from playbooks. |
| Merge request | GitLab's name for a pull request: a proposed change that is reviewed before it is merged. |
| Blast radius | How many users or systems one mistake affects. |
| Longhorn | Replicated block storage for Kubernetes that uses the nodes' own disks. |
| ZFS replication | Copying a VM's disk snapshots to another host on a schedule, so it can be started there. |
| Quorum | The majority of cluster members that must agree for the cluster to keep working. |
| Over-commit | Assigning more virtual resources than the physical host has. |
| Data space | A set of services that lets organisations share data under agreed policies: connectors, a catalogue, identity wallets and an issuer of credentials. |
| Virtual cluster | A Kubernetes control plane that runs as a workload inside another cluster. |
