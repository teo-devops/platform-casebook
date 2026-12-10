---
title: "Bare metal or Proxmox is the wrong question"
date: 2026-12-10
slug: who-changes-what
series: platform-casebook
part: 4
case: "0004"
categories:
  - Kubernetes
  - Proxmox
  - IaC
---

# Bare metal or Proxmox is the wrong question

*Part 4 of the platform-casebook series.*

I run eight identical servers. Five are a shared Kubernetes cluster on bare metal, where Argo CD
deploys four long-lived services from Git. Three are a Proxmox cluster, where developers get VMs
and k3s clusters by merge request, built by Terraform and Ansible in CI. People ask which one is
better. After a year of running both, I think the question is the wrong one. The shared cluster sat
on Kubernetes 1.30 while project clusters on Proxmox ran 1.33, on the same hardware, for the same
kind of software. The hardware was never the difference. What differs is **who may change what, and
how far a mistake travels**.

<!-- more -->

![Same hardware, two control models: on the left Argo CD reconciles a shared cluster from Git; on the right a reviewed request becomes VMs and k3s clusters through Terraform and Ansible run by CI](../../cases/0004-bare-metal-vs-proxmox/diagrams/two-control-models.svg)

## A namespace is as much autonomy as a shared cluster can give

On the shared cluster a team owns a namespace. It changes what is inside by merge request to its own
repository, and Argo CD applies it. One rule keeps this simple: **one workload, one namespace, one
AppProject, one Application, one repository**. Inside that fence, teams deploy on their own.

Everything outside the fence belongs to everyone, and so to nobody but the admin: the Kubernetes
version, the CRDs, the ingress controller, the gateway. When a project needed a component that
required Kubernetes 1.32, the shared cluster could not just move: every other tenant would move
with it. That upgrade became its own quarter-long project ([case 0001](../../cases/0001-scale-in-and-cp-only-upgrade/README.md)).

Two shared pieces failed silently along the way:

- **One ingress controller for all tenants.** Two workloads that publish the same path collide, and
  nginx picks one by age, with no error anywhere. Every workload now lives under its own prefix.
- **The fence holds only at deploy time.** The AppProject decides which manifests Argo CD accepts.
  The controller applies them as cluster-admin, and there are no NetworkPolicies: at runtime, every
  pod reaches every other pod.

## A whole cluster is cheap to give when the mistake stays inside it

On Proxmox, a developer writes one YAML file: a cluster family, a size from a closed catalogue,
a number of workers. A merge request shows a read-only Terraform plan; another person merges; CI
applies, Ansible installs k3s and the developer fetches a kubeconfig. The developer is cluster-admin
inside it, picks the Kubernetes version of its family, installs any CRD, and breaks nothing for
anyone else.

![Who may change what, ordered by blast radius: namespace contents, own VM or k3s cluster, shared cluster scope, hypervisor and network](../../cases/0004-bare-metal-vs-proxmox/diagrams/blast-radius-ladder.svg)

That freedom has a price, and the audit found it:

| What we found | What would have happened |
|---|---|
| The request's file name is the resource's identity | Renaming a file destroys the VM and its disk; the plan shows it as one more line |
| Proxmox left replica volumes behind after a delete | The next VM with that id failed to replicate 4,191 times, without an alert |
| One host had 56 GiB assigned on 62 GiB physical | The next VM placed there would have pushed it into swap |
| Each project cluster carries its own control plane | 4 to 8 GiB per cluster, before any workload runs |

## Only one side corrects drift, so name the other one honestly

Both sides keep Git as the source of truth, and both change only by merge request. They are not the
same thing:

- **Argo CD reconciles.** Every few minutes it compares Git with the cluster and reverts the
  difference. A `kubectl edit` is gone within minutes. That is GitOps as the
  [OpenGitOps principles](https://opengitops.dev/) define it: pulled and continuously reconciled.
- **Terraform and Ansible apply once per merge.** Between merges nothing looks. A manual change
  inside a VM stays there, and the drift job was not even scheduled.

Calling the second one "GitOps" made people assume a guarantee it does not give. It is
infrastructure as code by merge request: a good design, as long as it carries its real name and a
scheduled drift check.

## What to take to your own platform

1. **List the changes your users ask for, not the workloads they run.** Deploy a version, add a CRD,
   change the Kubernetes version, open a port.
2. **Place each change on a blast-radius ladder** and hand out autonomy up to the rung where a
   mistake stays inside one team.
3. **When a project needs a higher rung, give it its own cluster instead of more permissions** on
   the shared one: a VM-based cluster today, or a virtual cluster once your host cluster is current.
4. **Reconcile what lives inside a Kubernetes API; plan, review and apply by CI what lives outside
   it.** Then write down what each loop does not do.
5. **Label every isolation boundary** as deploy time, runtime or both. Ours turned out to be the
   first one only.
6. **Make capacity a sum.** A closed size catalogue on the VM side, memory requests on the
   Kubernetes side. Memory, not CPU, ran out first on both.

Full case, written as an audit report: [Case 0004](../../cases/0004-bare-metal-vs-proxmox/README.md).
