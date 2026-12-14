# Lab · Tailnet policy as code, enforced by real nodes

**Who this is for:** anyone about to manage a mesh VPN's access policy from Git, who wants to see that its tests mean what they say before trusting them.
**What you need first:** Docker with Compose v2 and `/dev/net/tun`, `openssl`, `python3`, `make`, about 200 MB of images, about 3 minutes for `make` and `make exercise`. No Tailscale account. Code: [`labs/tailnet-policy-as-code`](https://github.com/teo-devops/platform-casebook/tree/main/labs/tailnet-policy-as-code).

## What it reproduces

A tailnet policy for a small platform: an operator, hypervisors, a subnet router, container hosts, a Kubernetes cluster with its operator, a public cloud VM and disposable lab nodes. Deny by default (`"acls": []`), 8 grants, 7 tags and 37 tests: 12 the operator needs, 25 boundaries that must stay closed.

Headscale 0.29.8 loads the policy, rendered by `scripts/policy.py render`: the admins group becomes one lab user, and the `tests` block is removed, because Headscale does not document it and the lab runs those cases itself. Nine Tailscale 1.106.5 nodes join with pre-authorised keys: one personal key for the operator, one tagged key per tag. Every node listens on every port the tests use, so a refused connection was refused by the policy, not by a missing service.

## Run it

```bash
git clone https://github.com/teo-devops/platform-casebook && cd platform-casebook/labs/tailnet-policy-as-code
make check      # local: 19 unit tests, 37/37 cases
make            # the 37 cases on real nodes
make exercise
make clean
```

Measured on a laptop (2026-12-14):

| Run | Local check | Real nodes |
|---|---|---|
| Policy as written | 37 of 37 | 37 of 37, in about 80 s |
| Cloud VM's tag added to the hypervisor grant (`make exercise`) | 35 of 37: `tag:cloud → tag:hypervisor` on 22 and 8006 fail | 35 of 37: exactly those 2 connections go through |

## Questions it answers

- **Do the policy's tests hold with real traffic?** Yes: 37 of 37, as TCP connections (`nc -z`) and pings between tailnet addresses.
- **Does the local check agree with a real coordination server?** On every case of this policy, and on the 2 of the exercise.
- **Would a careless change be caught before it is applied?** The local check, which CI runs on every pull request, refuses it.
- **Are the denies real?** Yes: with the widened grant, the same deny cases become allowed connections.

## Mistakes it guards against

- `docker compose exec` reads standard input. Without `</dev/null` on each probe, the first one swallowed the rest of the case list and the run printed "1/1". The probe script now fails if it ran a different number of cases than the policy has.
- Right after the nodes join, one may not have an address yet; under `set -euo pipefail` that ended the script with no message. It now waits up to 30 s per node and says which one is missing.

## What it does not prove

Enforcement here is Headscale's, not the vendor's coordination server. The vendor's own `test` of the same file, in CI, is the authority. The local check evaluates only the subset of the syntax this policy uses, and refuses to judge anything else. The network is one flat Docker bridge: NAT and paths were [case 0006](../cases/0006-nat-traversal-lab/README.md).
