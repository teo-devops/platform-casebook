# ADR 0001 · Split the fleet by who needs to change what

- **Status:** accepted (the split); the 5 / 3 → 3 / 5 rebalance is planned
- **Date:** 2026-12
- **Case:** [0004](../README.md)

## Context

- Eight identical servers (32 threads, 62 GiB, one NVMe, 1 GbE), one admin, no managed services.
- Two kinds of tenants: long-lived shared services, and short-lived projects that each want to try a different version of the same stack, sometimes with cluster-scoped changes (CRDs, a newer Kubernetes, another ingress or gateway).
- The shared cluster stayed on Kubernetes 1.30 while a component that projects needed required 1.32 or later.
- Memory is the limiting resource on every server.

## Options

1. **Everything on one shared bare-metal Kubernetes cluster.** Lowest overhead, one stack. Exposure: every cluster-scoped change affects every tenant; projects wait for the slowest one; isolation only at deploy time.
2. **Everything on Proxmox, one cluster per tenant.** Hard isolation, free choice of versions. Cost: a control plane and a guest OS per tenant; no continuous reconciliation; long-lived services end up on clusters nobody upgrades.
3. **Virtual clusters inside one shared cluster.** Per-tenant API versions and CRDs without VMs. Cost: requires a current, well-sized host cluster, which this one was not.
4. **Split: a reconciled shared cluster for long-lived services, self-service VMs and k3s clusters for projects.** Each side matches the blast radius of the changes its tenants make. Cost: two stacks to run.

## Decision

Option 4. A tenant goes to the shared cluster when everything it needs to change fits inside a namespace; it gets its own VM or k3s cluster when it needs to change anything at cluster scope. Option 3 is revisited once the shared cluster is upgraded.

## Consequences

- Positive: teams deploy on their own within their fence; projects choose their Kubernetes version and CRDs without asking; a project's mistake cannot reach a shared service; the shared cluster changes only when the admin plans it.
- Negative: two stacks to patch and back up; per-cluster overhead on Proxmox; no drift correction on the VM side; capacity moves between sides only by moving whole servers.
- Required: every shared tenant has its own namespace, path prefix and memory requests; every VM or cluster comes from a request file, a reviewed plan and a CI apply; renames in the request repository are reviewed as destroys; a scheduled drift check; NetworkPolicies on the shared cluster before calling it multi-tenant.
