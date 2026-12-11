---
title: "The agent is not the gate"
date: 2026-12-11
slug: the-agent-is-not-the-gate
series: platform-casebook
part: 5
case: "0005"
categories:
  - Security
  - MLOps
---

# The agent is not the gate

*Part 5 of the platform-casebook series.*

AWS now lets an AI coding agent deploy web apps to Amplify Gen 3. You install a skill, sign the
AWS CLI in, and say "deploy my app to Amplify and give me the preview URL". The agent runs
`aws amplifygen3 create`, `deploy`, and hands back a link. For anyone who tests cloud and hybrid
architectures every week, that is real. Before my first deploy I read what else it can do
with the same credentials. The documentation lists **10 operations that need your yes**:
production deploys, deleting a backend with its databases and users, making an environment public.
The CLI enforces that yes by waiting for `--yes`, which the agent adds itself. **Two of the ten
never ask.**

<!-- more -->

![Two layouts of the same tool: as documented, one set of credentials reaches preview and production and the gate is a yes in the chat; as decided, the agent reaches only a sandbox account and production is deployed by a CI role from reviewed merges](../../cases/0005-agent-operated-paas/diagrams/where-the-gates-live.svg)

## What AWS shipped, in four commands

The [official guide](https://docs.aws.amazon.com/amplify/latest/userguide/deploy-with-ai-agents.html)
is short. You need the latest [AWS CLI v2](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html),
Node.js 24 or later, and credentials:

```bash
aws amplifygen3 help                                  # the subcommand ships with the CLI
aws login                                             # or: aws sso login
aws sts get-caller-identity                           # which account am I in?
aws agent-toolkit add-skill --skill-name aws-amplify  # then restart the agent
```

From there you talk to the agent. It creates the app, which writes an `amplify.jsonc` you commit,
and deploys to a `preview` environment. Ask for a backend and it turns on Postgres, sign-in and a
data API, runs them locally in Docker or [Finch](https://runfinch.com/), writes migrations with
row-level security, and ships the same migrations to the cloud
([Backend](https://docs.aws.amazon.com/amplify/latest/userguide/deploy-backend.html)). A network
connector routes the environment's outbound traffic through one of your VPCs, so the app can reach a
private database or, over a VPN, something on premises.

For an MLOps team that is the **front of a model**: a demo UI, a labelling tool, an internal
dashboard, an app that calls Bedrock through an
[integration](https://docs.aws.amazon.com/amplify/latest/userguide/integrations.html). Training and
serving stay where they are.

## The yes lives in the chat, and the CLI trusts the agent to ask

The skill is careful. When the CLI recognises an agent it sets `CI=true`, and a command that would
ask a question exits with code `252` and names the flag that answers it. The skill tells the agent to
stop, ask you, and add `--yes` only after your answer. It also refuses to delete the production
backend branch without an extra flag, and it tells the agent to pick the narrowest command.

All of that is **friction**: a gate that the agent's instructions enforce. It holds when the agent
reads its skill, reads your answer correctly, and is not steered by an instruction hidden in a file it
just opened. It does not hold otherwise, and three details make that matter:

- `access-control disable` does not prompt; it makes every deployment of an environment public.
- `app edit --backend remove --allow-destroy` does not prompt; it deletes the databases, their
  automated backups and the app's users.
- `deploy --app my-ap`, with a typo, creates a new app and its IAM roles without asking.

None of this is a flaw in the skill: the tool waits for a flag, and the agent holds the keyboard.

## What the install itself showed

I installed everything on a Linux workstation, without root, on 11 December 2026. Three things
were worth writing down:

| Measured | Value | Why it matters |
|---|---|---|
| AWS CLI | 2.43.7, `amplifygen3` included | nothing else to install for the CLI side |
| Where `add-skill` wrote | 3 directories, 7 agents | it configures every agent it detects, not only yours; `--agent` targets one |
| Node.js | 22.19 by default, 24 required | pin it per project instead of changing the default |

The skill is 98 reference files. Reading the networking one before connecting a VPC paid off: with
a connector attached, even npm and the app's own backend URL leave through your VPC, so a subnet
without a NAT route breaks the build and the app at once.

## Where it does not fit: one long-lived process with its state in memory

Not every implementation is meant for Amplify. Take a long-running **stateful service** in a
container: a test runner, a job orchestrator, a model server. It keeps its sessions, keys and results in the memory of one process, streams progress to the
browser for as long as a job lasts, and waits between steps. Amplify cannot host it, and the reasons
are in the skill's own references (`getting-started.md`, `troubleshooting-runtime.md`):

| What a stateful service needs | What Amplify Gen 3 offers |
|---|---|
| Any language, shipped as a container image | Server code only as a Node.js HTTP server, through `adapter-nodejs`; no container image |
| One process that keeps its state in memory | Server code runs as functions; more than one instance can be up, and *"the instance stops after a quiet spell"* |
| A stream that stays open for minutes | Every request is cut at **60 seconds** (`502`); WebSockets are refused with `400` |
| Timers and waits between steps | No cron and no background work: a timer runs only while an instance is up |

Such a service has to run as exactly one copy; Amplify is built for the opposite. The skill itself
points elsewhere for this shape: Lightsail, for *"one always-on container at a flat monthly
price"*. Those services stay on a container platform; Amplify hosts their stateless front.

## Move the gates that matter to where the agent cannot reach

The fix is old and boring: **production lives in another account**, and the agent never holds its
credentials. The agent signs in to a sandbox account with preview environments and a budget alarm.
Production changes only through a reviewed merge and a CI role
([Deploy with GitHub Actions](https://docs.aws.amazon.com/amplify/latest/userguide/build-with-amplifygen3-github-actions.html)),
which is what the [AWS multi-account guidance](https://docs.aws.amazon.com/whitepapers/latest/organizing-your-aws-environment/organizing-your-aws-environment.html)
recommends with or without agents. The chat confirmation stays, as friction on top of a
boundary.

It costs two accounts and one merge per production change. In return, a misread "yes" or an
injected instruction can reach, at worst, a sandbox you can wipe.

## What to take to your own platform

1. **List what your agent can do from the tool's reference**, not its landing page. Mark what
   creates, deletes, publishes or changes access.
2. **For each of those, name the enforcer**: the agent's instructions, the CLI, IAM or an account.
3. **Anything that protects production or data goes behind IAM or an account boundary.** The chat
   confirmation is the second line, never the first.
4. **Run `aws sts get-caller-identity` on the agent's shell** before the first prompt. If it shows
   production, stop.
5. **Install agent tooling per agent**, and list what it wrote.
6. **Check the runtime model before the deploy model.** A 60-second request limit and no
   persistent process rule out more services than any permission does.
7. **Write down what you have not measured yet.** I have not deployed; deploy time, cost and the IAM
   actions of a deploy come with the first preview in the sandbox.

Full case, written as an audit report: [Case 0005](../../cases/0005-agent-operated-paas/README.md).
