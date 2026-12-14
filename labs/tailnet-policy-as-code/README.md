# Lab · Tailnet policy as code, enforced by real nodes

A deny-by-default tailnet policy with 37 tests, checked two ways: locally, by a small
tool with no dependencies, and by real Tailscale nodes. The lab loads the policy into a
self-hosted coordination server (Headscale), starts one node per role, and tries every
test case as a real connection.

No Tailscale account, nothing installed on the host: everything runs in containers.
Explained in [docs/labs/tailnet-policy-as-code.md](../../docs/labs/tailnet-policy-as-code.md);
written up as [case 0007](../../docs/cases/0007-tailnet-policy-as-code/README.md).

```
                      "tailnet-lab" 172.31.0.0/24
  headscale 172.31.0.10 ── coordination + DERP, with policy.hujson
     ├── admin          the operator: group:admins, no tag
     ├── cloud          tag:cloud
     ├── hypervisor     tag:hypervisor
     ├── router         tag:router
     ├── docker         tag:docker
     ├── k8s            tag:k8s
     ├── k8s-operator   tag:k8s-operator
     └── lab, lab2      tag:lab (two, to test tag:lab → tag:lab)
```

```sh
make check      # the tool's unit tests and the 37 cases, locally (no containers)
make            # certificates, policy, Headscale, 9 nodes, the 37 cases
make exercise   # widen one grant on purpose, watch both checks catch it, restore
make clean      # stop everything and delete certs/ and work/
```

| File | What it is |
|---|---|
| `policy.hujson` | The policy: groups, tagOwners, `"acls": []`, 8 grants, 37 tests |
| `scripts/policy.py` | `check` (rules + tests), `cases` (one line per case), `render` (JSON for Headscale) |
| `tests/test_policy.py` | 19 unit tests of the tool |
| `scripts/probe.sh` | Tries every case on the nodes; fails if it ran fewer cases than the policy has |
