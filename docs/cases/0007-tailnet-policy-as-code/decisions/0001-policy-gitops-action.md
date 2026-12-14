# ADR 0001 · Manage the tailnet policy with the vendor's GitOps action, not Terraform

- **Status:** accepted
- **Date:** 2026-12
- **Case:** [0007](../README.md)

## Context

- One file, the tailnet policy, decides who reaches every server: an internet-facing cloud VM, the hypervisors, the subnet router, container hosts and a Kubernetes cluster.
- In the console it can be edited by anyone with admin rights, with no review and no test.
- The policy format has a `tests` section: the vendor rejects a policy whose tests fail.
- Grants only add access. A boundary can only be a test.
- At this point only the policy needs managing. Keys, DNS and tailnet settings are few and change rarely.
- The vendor documents that the GitOps flow overwrites console edits on its next apply, and that console editing can be locked.

## Options

1. **Console, by hand.** No cost to set up. Exposure: any edit applies at once, unreviewed and untested; history only in the vendor's audit log.
2. **The vendor's GitOps action** (`test` on pull requests, `apply` on merge). Cost: an OAuth client with the policy scope as a CI secret, a workflow of about 60 lines. No state: the file in Git is the state. The vendor's own evaluation runs on every pull request.
3. **The vendor's Terraform provider.** Manages the policy and also keys, devices, DNS and settings. Cost: Terraform, a backend, a state file to store, lock and protect, and no `test` step in a pull request without building one. Exposure: the state can drift from the tailnet or leak.

## Decision

Option 2: the policy is changed only through pull requests, tested by the vendor on each one and applied by the GitOps action on merge; the console is locked against policy edits.

## Consequences

- Positive: every change is reviewed, tested by the vendor and reproducible from Git; a boundary that a change would open fails the pull request; nothing to store besides the file.
- Negative: an OAuth client that can rewrite the policy lives in CI; a merge applies immediately; the first apply needs a bootstrap step so that servers are tagged before the network closes.
- Required: the OAuth client in a protected CI environment; every grant with an accept test and every boundary with a deny test; `"acls": []` in the file; console editing locked after the first apply. **Revisit** when keys, DNS or settings also need to be code: then the Terraform provider pays off and the policy becomes one of its resources.
