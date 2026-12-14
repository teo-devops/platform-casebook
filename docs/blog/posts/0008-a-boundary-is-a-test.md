---
title: "A boundary is a test, not a rule"
date: 2026-12-14
slug: a-boundary-is-a-test
series: platform-casebook
part: 8
case: "0007"
categories:
  - Networking
  - Security
---

# A boundary is a test, not a rule

*Part 8 of the platform-casebook series.*

The most important line in my tailnet policy is not in it. "The internet-facing VM never
reaches the hypervisors" is not a rule anywhere: in Tailscale's policy format, grants only add
access, so a boundary can only be the absence of a grant. The next grant someone adds for
another reason can fill that absence. So I wrote the boundaries as tests: 25 of the policy's
37. When I widened one grant on purpose, exactly 2 of them failed in a local check, and on
real nodes exactly those 2 connections went through.

<!-- more -->

![Only the operator has grants towards servers; no server reaches another; the cloud VM is reachable over SSH and reaches nothing](../../cases/0007-tailnet-policy-as-code/diagrams/access-map.svg)

## Grants only add, so there is nowhere to write "never"

A grant says a source may reach a destination on some ports. A more specific grant does not
narrow a broader one; the vendor's documentation says it adds to it. There is no deny grant.
Whatever no grant allows is denied, which sounds safe, until you try to write down the thing
that must stay denied.

The policy has a `tests` section for this. A test says a source **must** reach a `host:port`, or
**must not**, and if any test fails the vendor rejects the whole file. A boundary written as a
deny test is the only kind that a later change cannot silently undo:

```hujson
{
	"src":  "tag:cloud",
	"deny": ["tag:hypervisor:22", "tag:hypervisor:8006", "tag:router:22",
	         "tag:k8s:443", "tag:docker:443", "tag:lab:22"],
},
```

My policy has 8 grants and 37 tests: 12 accepts for what the operator needs, and 25 denies for
what must never open. Every grant towards a tag must have at least one accept test, or the
local check refuses it, so a change always comes with its proof.

## "Deny by default" depends on one empty section

The vendor's documentation is explicit: without an `acls` section, the default policy applies,
and it allows everything; an empty `acls` section denies everything. Grants do not change
that. A policy with eight careful grants and no `acls` section is open, and it reads as
restrictive in review.

So the file carries `"acls": []`, empty on purpose, and the local check fails without it. It
is the one line whose absence would have made every other line irrelevant.

## The tests have to be able to fail

A deny test against a port nobody listens on passes whatever the policy says. To know the tests
mean something, I loaded the same file into Headscale, a self-hosted coordination server, and
started nine real Tailscale nodes, one per role, each listening on every port the tests use.

![With the policy as merged, all 37 cases hold locally and on real nodes; with one widened grant, the same 2 cases fail locally and are allowed on the nodes](../../cases/0007-tailnet-policy-as-code/diagrams/exercise-result.svg)

The 37 cases held on the nodes as they did locally. Then the exercise: add the cloud VM's tag to
the source of the hypervisor grant, the kind of change a hurried pull request makes. The local
check failed on 2 cases, the cloud VM reaching the hypervisors on 22 and 8006. Loaded into
Headscale anyway, the nodes let exactly those 2 connections through. The tests catch the
change, and the denies they report come from the policy.

## What to take to your own platform

- **Write the boundaries first**, as deny tests, starting with anything exposed to the internet.
  Then the grants.
- **Make "allow all" impossible by accident:** the empty `acls` section, and a check that fails
  without it.
- **Give every grant an accept test** and every boundary a deny test; refuse a change that
  brings one without the other.
- **Prove the tests can fail once:** make one deliberately wrong change and watch it fail, with
  something listening on the other side.
- **Plan the first apply:** a deny-by-default policy cuts off any server that is not tagged yet,
  and a tag cannot be set before the policy declares it. Declare the tags first, tag, then close.

Full case, written as an audit report: [Case 0007](../../cases/0007-tailnet-policy-as-code/README.md).
