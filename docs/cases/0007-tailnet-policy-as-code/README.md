# Case 0007 · A tailnet policy that proves its own boundaries: 37 tests, run on real nodes before anything is applied

**Who this is for:** platform engineers and homelab builders who are about to manage a mesh VPN's access policy (Tailscale's tailnet policy file, or Headscale's) from Git, and want a change that opens the wrong door to fail before it is applied. You do not need to have written a tailnet policy before.
**What you need first:** what a pull request and a CI job are, and what a TCP port is. Every other term is explained where it first appears and in the [glossary](#glossary).

**Type:** design and rehearsal before adopting a tool · **Stack:** Tailscale policy file (HuJSON, grants and tests), Tailscale's GitOps action, Headscale 0.29.8, Tailscale 1.106.5, Python standard library, Docker · **Outcome:** a deny-by-default policy with 8 grants, 7 tags and 37 tests; the 37 cases held both in a local check and with real traffic between 9 nodes; widening one grant made exactly the same 2 cases fail in both; 6 findings, 2 of them in the test harness itself.

Training handout with all diagrams: [guide.html](guide.html).

!!! tip "Read next"
    **Blog posts from this case:**
    [A boundary is a test, not a rule](../../blog/posts/0008-a-boundary-is-a-test.md) ·
    [The harness said 1/1](../../blog/posts/0009-the-harness-said-one-of-one.md)

    **Labs:** [Tailnet policy as code, enforced by real nodes](../../labs/tailnet-policy-as-code.md)

---

## 1. Executive summary

The mesh VPN measured in [case 0006](../0006-nat-traversal-lab/README.md) was about to carry all admin access: a public cloud VM, two hypervisors, a subnet router, container hosts and a small Kubernetes cluster. Who can reach what is decided by one file, the **tailnet policy**. Edited by hand in a web console, it has no review, no history and no test. One careless grant gives the internet-facing VM a path into the hypervisors.

So the policy moved into Git before the first device joined: a pull request runs the repository's own rules and the policy's 37 test cases locally, then the vendor's own test; merging applies it. Before trusting any of that, a lab loaded the same file into a self-hosted coordination server (Headscale) and tried every test case as a real connection between 9 nodes, one per role.

![A pull request runs a local check of the rules and 37 cases, then the vendor's test; merging applies the policy; a lab tries the same cases on real nodes](diagrams/policy-pipeline.svg)

- **The risk:** a tailnet policy that is "deny by default" in the documentation and "allow all" in practice, because a section was missing; or a boundary that nobody wrote down, opened by a grant added for something else.
- **The decision:** the policy lives in Git and is applied only by the vendor's GitOps action, after the vendor's test passes. Every boundary is a **test**, because grants can only add access ([ADR](decisions/0001-policy-gitops-action.md)).
- **What was validated:** the 37 cases held on real nodes as they did locally. Adding the cloud VM's tag to the hypervisor grant failed the local check on exactly 2 cases, and on the nodes exactly those 2 connections went through. The tests see the change, and the denies come from the policy, not from a port nobody listens on.
- **What the audit corrected:** six patterns, from a missing section that would have meant "allow all", to the order that avoids locking servers out on the first apply, to a test harness that once reported 1 of 1 cases instead of 37.
- **Residual risk, accepted and written down:** the lab's enforcement is Headscale's, not the vendor's. The vendor's own test runs in CI on every pull request, and the first apply on the real tailnet is the last check.

---

## 2. Situation

| | Before | After |
|---|---|---|
| Where the policy lives | A web console, edited by hand | One HuJSON file in Git; the console is read-only |
| What happens without rules | The vendor's default policy: everything reaches everything | `"acls": []` plus 8 grants: what is not granted does not pass |
| Server identity | The person who enrolled the server | A tag per role, owned by the admins group |
| How a change is checked | Not at all | 37 cases locally, then the vendor's test, then apply; the same cases on 9 real nodes on demand |
| What "the cloud VM cannot reach home" means | An intention | 6 deny cases that fail the pull request if anything opens it |

## 3. Constraints

1. **No vendor account while designing.** Everything had to be checkable without one: locally, and against a self-hosted coordination server.
2. **No dependencies in the check.** The local tool is Python's standard library only. It reads a file that decides who reaches the hypervisors, so it should not pull anything from the internet to do it.
3. **One way to change it.** If the console stays editable, the next apply silently overwrites what was changed there (the vendor documents this), and two sources of truth disagree.
4. **Every claim measured or quoted.** The syntax rules come from the vendor's policy documentation (Appendix A); every result comes from the lab and is reproducible with one command.

---

## 4. Analysis

### 4.1 What a tailnet policy is made of

| Piece | What it does |
|---|---|
| **Groups** | Named lists of users, so a rule does not name a person |
| **Tags** | The identity of a *server*. A tagged node stops belonging to the user who enrolled it |
| **tagOwners** | Who may put each tag on a node. A tag can own another tag: here the Kubernetes operator may put `tag:k8s` on the proxies it creates |
| **Grants** | One permission each: `src` may reach `dst` on these ports (`ip`) |
| **Tests** | Assertions: this source **must** reach this `host:port`, or **must not**. If one fails, the vendor rejects the whole policy |

### 4.2 Two rules of the syntax decide the design

**Grants only add.** A more specific grant does not narrow a broader one; it adds to it. There is no "deny" grant. Whatever no grant allows is denied, but there is nowhere to write "this must never be allowed". A boundary like "the cloud VM never reaches the hypervisors" can only be an **absence**. The next grant someone adds for another reason can fill that absence without anyone noticing. Unless the boundary is a test: then the policy is rejected.

**No section, no filter.** The vendor's documentation says that without an `acls` section the default "allow all" policy applies, and that an empty one denies everything. Grants alone do not change that. A policy with grants and no `acls` section is open. So the file carries `"acls": []`, empty on purpose, and the local check fails without it (F1).

### 4.3 The access map

![Only the operator has grants towards servers; no server reaches another; the cloud VM is reachable over SSH and reaches nothing; lab nodes only reach each other](diagrams/access-map.svg)

Eight grants, all from the operator except one: lab nodes reach other lab nodes. No grant has a server as its source towards another server. The 37 tests are 12 accepts (what the operator needs) and 25 denies (the boundaries):

| Source | Must reach | Must not reach |
|---|---|---|
| Operator | each server on its admin ports (10 cases, ICMP included) | the cloud VM's service port, a hypervisor proxy port, SSH on container hosts, the Kubernetes API port (it goes through the operator's proxy on 443) |
| Cloud VM | — | every other server (6 cases) |
| Lab nodes | each other (2 cases) | every non-lab server (6 cases) |
| Kubernetes, container hosts, router | — | hypervisors and the cloud VM (9 cases) |

SSH stays the ordinary OpenSSH server with a key, carried over the tailnet. The vendor's own SSH feature is not used: losing the vendor account must not open a door on the servers, and the key stays a second barrier.

### 4.4 Options for "policy as code"

| Option | State to protect | Tests in the pull request | What it can manage | Exposure if misused |
|---|---|---|---|---|
| Console, by hand | — | none | everything | any edit applies at once, unreviewed |
| **Vendor's GitOps action** | none: the file is the state | `action: test` runs the vendor's own evaluation | the policy file | a merge applies; the console must be locked or it is overwritten |
| Terraform provider | a state file to store, lock and back up | not without extra work: the vendor evaluates on apply | the policy plus keys, devices, DNS, settings | the same, plus a state file that can drift or leak |

For a policy alone, the action wins: no state, and the vendor's own test on every pull request. Terraform pays off when keys, DNS and settings also become code; that is the point to revisit (ADR).

### 4.5 Why a local check and a lab, if the vendor tests anyway

The vendor's test is the authority, but it needs an account, a credential in CI and the network. The local check answers in about a second, with nothing. It evaluates only the **subset of the syntax this policy uses** (tags, groups, `autogroup:self`, `*`, ports, ranges, `icmp:*`) and answers "not evaluable locally" to anything else, instead of a false green. The lab answers a different question: do these tests mean what they say when real packets meet a real filter? That is what §6 measured.

---

## 5. Decision

The tailnet policy lives in Git and is applied only by the vendor's GitOps action: tested on every pull request, applied on merge, with the console locked. Every boundary is a deny test. See [ADR 0001](decisions/0001-policy-gitops-action.md).

**What it costs:**

- An OAuth client with the policy scope, stored as a CI secret. It can rewrite who reaches what, so it lives in a protected CI environment.
- Discipline: a grant without its tests fails the local check (every grant to a tag needs an accept test), so every change is two edits.
- A bootstrap step on day one, because a deny-by-default policy cannot be applied before the servers carry their tags (F2).

---

## 6. Validation before production

The lab: Headscale 0.29.8 with the policy rendered for it (the admins group becomes one lab user, and the `tests` block is removed because Headscale does not document it), and 9 Tailscale 1.106.5 nodes in containers: one untagged node for the operator, one per tag, and a second lab node. Every node listens on every port the tests use, so a refused connection was refused by the filter, not by a missing service.

| Question | Answer | How |
|---|---|---|
| Do the 37 cases hold on real nodes? | **Yes, 37 of 37** | Each case tried as a TCP connection (`nc -z`) or a ping from the source node to the destination's tailnet address |
| Does the local check agree with real enforcement? | **Yes, on all 37 cases and on the 2 of the exercise** | Same file, both evaluations |
| Would a widened grant be caught? | **Yes, by both** | The cloud VM's tag added to the hypervisor grant: the local check fails on exactly 2 cases; loaded anyway, the nodes let exactly those 2 connections through |
| Are the denies produced by the policy? | **Yes** | With the widened grant, the same deny cases turn into allowed connections, so the lab can see both outcomes |
| Can the policy be applied on day one without locking anyone out? | **Yes, in a fixed order** | A bootstrap policy that only declares tags, then tags, then apply (§8) |

![With the policy as merged, all 37 cases hold locally and on real nodes; with one widened grant, the same 2 cases fail locally and are allowed on the nodes](diagrams/exercise-result.svg)

**Limits of the rehearsal.** Enforcement in the lab is Headscale's, not the vendor's: the vendor's own test runs in CI on every pull request and is the authority. One pass of the 37 cases takes about 80 seconds, so the lab is a tool for risky changes, not a gate on every commit.

---

## 7. Audit findings

| # | Pattern | What would have happened | Severity | Correction |
|---|---|---|---|---|
| F1 | Trusting "deny by default" without reading what an empty section means | A policy with grants and no `acls` section is the vendor's "allow all": every node reaches every node, and the policy looks restrictive in review | High | Write the empty section on purpose and make the local check fail without it (§4.2) |
| F2 | Closing the network before the identities it relies on exist | The first deny-by-default apply cuts off any server not yet tagged, including the one you reach over SSH; and the tag cannot be set until the policy declares it | High | Bootstrap: apply a policy that only declares tags and still allows everything, tag the servers, check access, then apply the real one |
| F3 | Writing a boundary as a missing rule | Grants only add: a grant added later for another reason fills the gap and nothing complains | Medium | Every boundary is a deny test; the policy is rejected if one fails (§4.2) |
| F4 | Testing a deny against a port nobody listens on | Every deny passes because nothing answers, and the test suite proves nothing about the filter | Medium | Listen on every tested port, and run the widened-grant exercise once to see the denies flip (§6) |
| F5 | A test harness that runs fewer cases than it should and reports green | The first run printed "1/1": `docker compose exec` read the rest of the case list from standard input. Later, a node without an address yet ended the script silently under `set -euo pipefail` | Medium | Count the cases the policy has and fail if the harness ran a different number; wait for readiness and fail loudly |
| F6 | Gating on readiness where nothing is applied | A "no placeholders left" check ran on every push to main, so main went red before there was any account to apply to | Low | Run the readiness check in the job that applies, right before it applies |

F5 and F6 are mistakes made while building this, found by running it; they are here because the pattern is general.

---

## 8. Execution

Nothing in production changed in this case: it is the design and the rehearsal. The lab runs with one command and is described in [the lab page](../../labs/tailnet-policy-as-code.md):

```sh
make -C labs/tailnet-policy-as-code check      # local: the tool's 19 unit tests and the 37 cases
make -C labs/tailnet-policy-as-code            # certificates, Headscale, 9 nodes, the 37 cases
make -C labs/tailnet-policy-as-code exercise   # widen one grant, watch both checks catch it
make -C labs/tailnet-policy-as-code clean
```

On the real tailnet the order is fixed (F2):

1. Paste a bootstrap policy into the console: groups and tagOwners only, no rules, so the default still allows everything.
2. Tag every existing server, and check that admin access still works.
3. Configure CI: the OAuth client's secret, the tailnet name, a protected environment for the apply.
4. Merge the real policy: CI tests and applies it. Check that SSH to the cloud VM works and its service port does not answer over the tailnet.
5. Lock the console against edits.

---

## 9. A method you can reuse

1. **List the roles**, not the machines: operator, each kind of server, anything public, anything disposable. One tag per role.
2. **Write the boundaries first**, as deny tests: what must never reach what, starting with anything exposed to the internet.
3. **Then the grants**, each with a comment saying why it exists, and each with an accept test.
4. **Make "allow all" impossible by accident:** the empty section, and a check that fails without it.
5. **Check locally, then with the vendor, then apply,** in that order, in CI.
6. **Rehearse once with real traffic**, including one deliberately wrong change, so you have seen the tests catch it.
7. **Plan the first apply** so that nothing is cut off: identities before rules.

**Checklist for your own platform**

- [ ] Your policy file says what happens with no rules, explicitly.
- [ ] Every server has a tag; no server is reachable as a person's device.
- [ ] Your internet-facing node has deny tests towards everything else.
- [ ] The test suite counts what it ran, and fails if the count is wrong.
- [ ] You have watched one wrong change fail CI.
- [ ] The console cannot be used to change the policy.

---

## Appendix A · Further reading

- Tailscale, [Tailnet policy file syntax](https://tailscale.com/kb/1337/policy-syntax): sections, tests, tagOwners.
- Tailscale, [Grants](https://tailscale.com/kb/1324/grants) and [grants syntax](https://tailscale.com/docs/reference/syntax/grants): additive grants, `ip` forms, ICMP.
- Tailscale, [ACLs](https://tailscale.com/kb/1018/acls): the default "allow all" policy without an `acls` section.
- Tailscale, [Tags](https://tailscale.com/kb/1068/tags) and [targets](https://tailscale.com/kb/1396/targets): tag owners, autogroups.
- Tailscale, [GitOps for the policy with GitHub](https://tailscale.com/kb/1306/gitops-acls-github) and the [gitops-acl-action](https://github.com/tailscale/gitops-acl-action): `test` and `apply`, and console edits being overwritten.
- Headscale, [policy](https://headscale.net/stable/ref/policy/) and [tags](https://headscale.net/stable/ref/tags/): what the self-hosted server supports.

## Glossary

| Term | Meaning |
|---|---|
| Tailnet | The private network a mesh VPN builds between your devices. |
| Tailnet policy | The file that decides which nodes reach which, on which ports. |
| HuJSON | JSON with comments and trailing commas; the policy file's format. |
| Grant | One permission: a source may reach a destination on some ports. Grants only add access. |
| Tag | The identity of a server, instead of the user who enrolled it. |
| tagOwners | Who may put a tag on a node. |
| Policy test | An assertion in the policy file that a source must, or must not, reach a `host:port`. |
| Headscale | An open-source implementation of the coordination server, used here to enforce the policy without an account. |
| GitOps action | The vendor's CI action that tests the policy in a pull request and applies it on merge. |
| Bootstrap policy | A temporary policy that only declares tags, so servers can be tagged before the real policy closes the network. |
