---
title: "The harness said 1/1"
date: 2026-12-14
slug: the-harness-said-one-of-one
series: platform-casebook
part: 9
case: "0007"
categories:
  - Security
  - Change management
---

# The harness said 1/1

*Part 9 of the platform-casebook series.*

My tailnet policy has 37 test cases, and I built a script to try each one as a real connection
between nodes. The first time it ran, it printed one row, a tick, and "1/1 cases as the policy's
tests expect". Exit code 0. Nothing had failed: 36 cases had simply never run. Later, the
same script, run seconds after the nodes joined, ended with no output at all. Both bugs make a
security check look green while it checks nothing. Both have the same fix: the harness has to
know how much work it was supposed to do.

<!-- more -->

![A pull request runs a local check of the rules and 37 cases, then the vendor's test; merging applies the policy; a lab tries the same cases on real nodes](../../cases/0007-tailnet-policy-as-code/diagrams/policy-pipeline.svg)

## The first probe ate the list

The script reads the cases line by line from a pipe and, for each one, runs `nc` inside the
source container with `docker compose exec`. That command forwards its standard input to the
container. The first probe inherited the loop's input, read the other 36 lines, and threw them
away. The loop found nothing left to read, and reported what it had: one case, one pass.

The fix for that bug is one redirect per probe, `</dev/null`. The fix for the *class* of bug is
different: the script now asks the policy how many cases it has, and fails if it ran another
number.

```sh
expected=$(python3 scripts/policy.py cases "$policy" | wc -l)
...
if ((ok + bad != expected)); then
  echo "✗ ran $((ok + bad)) cases, the policy has $expected" >&2
  exit 1
fi
```

With the old bug put back on purpose, the script now says "ran 1 cases, the policy has 37" and
exits 1.

## A strict shell exited without a word

The second failure came right after `make join`. The script starts by asking each node for its
tailnet address. One node did not have it yet, `tailscale ip` returned an error, and under
`set -euo pipefail` that ended the script before the line that would have said which node was
missing. No table, no message, exit 1.

Strict mode did its job, stopping instead of testing against an empty address, but it stopped
before the script could explain itself. The script now waits up to 30 seconds for each node's
address and, if it never comes, says which node and what to run.

## Gates belong where things are applied

The same week produced a third, smaller version. The policy carries a placeholder for the
operator's login until the account exists, and a "no placeholders left" check guards the apply.
I first ran it on every push to main, so main went red with nothing to apply to. It now runs in
the job that applies, right before it applies. A gate that fails where nothing happens teaches
people to ignore red.

## What to take to your own platform

- **Count the work.** A test runner should know how many checks exist and fail if it ran a
  different number. "N/N passed" is only meaningful when N is right.
- **Put the old bug back once.** After fixing a harness, reintroduce the bug on purpose and
  confirm the harness now goes red.
- **Wait for readiness, then fail loudly.** Strict shell settings stop early; make sure the
  message comes before the exit.
- **Watch for commands that read standard input** inside loops that read from a pipe:
  `docker compose exec`, `ssh`, `kubectl exec -i`.
- **Gate where the action happens.** A readiness check belongs in the job that applies, not on
  every push.

Full case, written as an audit report: [Case 0007](../../cases/0007-tailnet-policy-as-code/README.md).
