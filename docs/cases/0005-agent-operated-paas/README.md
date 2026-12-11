# Case 0005 · An AI agent can deploy to the cloud, but the gates that matter must live outside the agent

**Who this is for:** platform, DevOps and MLOps engineers who are asked to let an AI coding agent create and deploy cloud resources, and who must decide what that agent's credentials may reach; also heads of platform who own the cloud account the agent will touch.
**What you need first:** knowing what a cloud account, an IAM role and a CI pipeline are. Agent skills, preview environments and the rest are explained where they first appear and in the [glossary](#glossary).

**Type:** pre-adoption review of a new managed service, written from its documentation and a workstation install, before any deployment · **Stack:** AWS Amplify Gen 3 (`aws amplifygen3`), AWS CLI v2, the `aws-amplify` agent skill, Claude Code, Docker or Finch for the local backend · **Outcome:** 1 install measured (CLI 2.43.7, skill v3 written to 3 directories for 7 named agents); 7 findings, 2 high; production and destroy gates moved from the agent's chat to account boundaries before the first deploy.

Training handout with all diagrams: [guide.html](guide.html).

!!! tip "Read next"
    **Blog posts from this case:**
    [The agent is not the gate](../../blog/posts/0005-the-agent-is-not-the-gate.md)

    **Related cases:** [0004 · Same eight servers, two control models](../0004-bare-metal-vs-proxmox/README.md), the same "who may change what" question on owned hardware · [0003 · Python environments](../0003-python-environments/README.md), runtime drift on the workstation

---

## 1. Executive summary

AWS published a way to let an **AI coding agent** deploy web apps to **AWS Amplify Gen 3**: you install a *skill* (a folder of instructions the agent loads on demand), sign the AWS CLI in, and tell the agent "deploy my app to Amplify and give me the preview URL". The agent runs `aws amplifygen3 create` and `aws amplifygen3 deploy`; it can also add a backend (Postgres, sign-in, a data API), run it locally in Docker or Finch, write migrations and ship them to the cloud ([AWS documentation](https://docs.aws.amazon.com/amplify/latest/userguide/deploy-with-ai-agents.html)).

For a team that tests cloud and hybrid architectures every week, this is useful: a shareable preview of a model's demo UI or an internal tool in minutes, with the same migrations on a laptop and in the cloud. The question this case answers is narrower: **what may the agent's credentials reach on day one?**

![Two layouts of the same tool: as documented, one set of credentials reaches preview and production and the gate is a yes in the chat; as decided, the agent reaches only a sandbox account and production is deployed by a CI role from reviewed merges](diagrams/where-the-gates-live.svg)

- **The risk:** the documentation lists ten operations that need the user's confirmation, among them production deploys and deleting a backend. That confirmation is a question the agent asks in the chat. The CLI enforces it only by exiting with code `252` until the agent adds `--yes`, and two of the listed operations do not prompt at all.
- **The decision:** keep every gate that protects production or data outside the agent. The agent's credentials reach one **sandbox account** with preview environments only; production lives in another account that only a **CI role** deploys, from reviewed merges ([ADR](decisions/0001-gates-outside-the-agent.md)).
- **What was validated:** the install, on one Linux workstation on 11 December 2026: the CLI, the skill, the runtime. Every other claim comes from the AWS documentation or from the skill's own reference files, and the text says which.
- **What the audit corrected:** 7 patterns ([section 7](#7-audit-findings)). The two most serious: the confirmation lives in the conversation, and a typo in `--app` creates a new app and its IAM roles without asking.
- **Where it does not fit:** a stateful, always-on service. A container that keeps its state in one process and streams progress for minutes is ruled out by the runtime model: Node.js-only server code, 60-second requests, no persistent instance ([section 4.4](#44-where-it-does-not-fit-a-long-lived-process-with-state-in-memory)).
- **Residual risk, accepted and written down:** no deploy has been measured yet, so cost, deploy time and the exact IAM actions of the service are still unread; the sandbox account carries a budget alarm until they are.

---

## 2. Situation

| | Before this review | After it |
|---|---|---|
| AWS CLI on the workstation | not installed | v2.43.7, in the user's home, no root |
| `aws amplifygen3` subcommand | not available | available: `create`, `deploy`, `local`, `backend`, `branch`, `access-control`, `network`, among others |
| Agent skill `aws-amplify` | none | v3, 98 reference files, 972 KiB, in `~/.claude/skills`, `~/.agents/skills` and a third agent's folder |
| Node.js | 22.19 by default | 24.24 installed next to it; the documentation asks for 24 or later |
| AWS credentials | none | pending: `aws login` opens a browser, so the person runs it |
| Production gate | not designed | account boundary, decided before the first deploy |

## 3. Constraints

1. **The agent acts with the credentials it finds.** Whatever the AWS CLI on that workstation may do, the agent may do. There is no separate "agent identity" unless one is created.
2. **The work is cloud and hybrid.** Some apps will need private resources in a VPC or on premises, reached over a VPN; that path has to work before anyone relies on it.
3. **No deploy yet.** This review happens before the first deploy, on purpose. Numbers about deploy time and cost do not exist in this case.
4. **A small team.** One person sets up the accounts. Whatever is decided must be cheap to keep.

## 4. Analysis

### 4.1 Three concepts the decision depends on

- **Agent skill.** A folder with a `SKILL.md` and reference files that an agent loads when a request matches its description ([Claude Code skills](https://code.claude.com/docs/en/skills)). The `aws-amplify` skill tells the agent which `aws amplifygen3` command answers which request, and which ones need a yes first.
- **CI mode.** When the CLI recognises an agent, it sets `CI=true`. A command that would ask a question exits `252` instead and names the flag that answers it. The agent then asks the person, and adds `--yes` after a yes (skill reference `agent-workflows.md`).
- **Environments.** An Amplify Gen 3 app has a `preview` and a `production` environment by default; `deploy` without `--env` goes to `preview`. A backend has a branch per deployment, with its own Postgres.

### 4.2 Where the gate can live, compared by exposure

| Gate | What enforces it | What gets past it |
|---|---|---|
| The agent asks in the chat | the skill's instructions | a misread answer, a prompt injected into a file the agent reads, an agent without the skill, the two commands that do not prompt |
| The CLI refuses without `--yes` | exit code `252` in CI mode | anything that adds `--yes`, which is exactly what the agent is told to do after a yes |
| IAM in the agent's account | AWS, on every API call | nothing the role is not allowed to do |
| A separate account for production | AWS Organizations, by construction | only the CI role and the people who own that account |

The first two are useful **friction**, and the skill is careful: it lists ten operations that need a yes, it refuses to delete the production backend branch without `--allow-deployed-branch`, and it tells the agent to pick the narrowest command. They are still instructions to a language model. The last two are **boundaries**: they hold whether the agent behaves or not.

### 4.3 Where Amplify fits in a DevOps and MLOps platform

Amplify Gen 3 hosts web apps: React, Next.js, Astro, Vue and static sites, with an optional Postgres backend, sign-in and row-level security. For an MLOps team that makes it the **front** of a model: a demo UI, a labelling tool, an internal dashboard, an app that calls Bedrock or reads S3 through an integration without passwords. It does not train or serve models; that stays on the platform that already does it.

The hybrid part is concrete: the **local stack** runs the same Postgres, auth and data API in Docker or Finch, and the same `migrations/` folder goes to the cloud. To reach a private database or an on-premises service, a **network connector** sends the environment's outbound traffic through one of your VPCs.

![The hybrid loop: a local stack on Docker or Finch, Git with amplify.jsonc and migrations, an Amplify preview with managed Postgres, a network connector that sends all egress through a VPC, and a private resource in that VPC or on premises](diagrams/hybrid-loop.svg)

### 4.4 Where it does not fit: a long-lived process with state in memory

Not every implementation can be deployed on Amplify, or was designed for it. A common kind of backend makes the point: a long-running **stateful service** packaged as a container (a test runner, a job orchestrator, a model server). It keeps its sessions, keys and results in the memory of a single process, must never run as two copies, streams progress to the browser for as long as a job lasts, and waits between steps. A service of that shape is ruled out by the runtime model, before any question of permissions. Every limit below is read in the skill's references (`getting-started.md`, `troubleshooting-runtime.md`, `metrics.md`, `SKILL.md`):

| What a stateful service needs | What Amplify Gen 3 offers | Fits? |
|---|---|---|
| Any language, shipped as a container image | Server code only as a Node.js HTTP server through `@aws-amplifygen3/adapter-nodejs` (Express, Fastify, Koa, Hono); no container image | No |
| One process holding its state in memory, never two copies | Server code runs as functions; each instance that is up is counted apart, and "the instance stops after a quiet spell" | No |
| A Server-Sent Events stream open as long as a job | Function timeout 60 seconds (`502`), Next.js middleware 10 seconds; WebSockets get `400` | No |
| Timers and waits between steps | No cron or scheduled trigger; a timer runs only while an instance is up | No |
| Request bodies over 6 MB | Empty `400` above 6 MB | Depends on the service |

The skill itself sends this shape elsewhere: "**Use Lightsail instead** for … one always-on container at a flat monthly price". The same limits apply to MLOps services that stream long inference, keep a model loaded between requests or run background training: they stay on a container platform. Amplify is for the stateless front of those services.

### 4.5 What the industry does, and why

Keeping production in its own account and deploying it only from CI is the default of the [AWS multi-account guidance](https://docs.aws.amazon.com/whitepapers/latest/organizing-your-aws-environment/organizing-your-aws-environment.html), long before agents. What changes with an agent is who types the commands. A person with production credentials on a laptop is a risk that teams already manage by habit; an agent with the same credentials has no habit, only instructions. The cheapest response is the old one: the agent never holds production credentials.

## 5. Decision

The agent operates Amplify in a sandbox account, in preview environments, with the person's yes for anything destructive; production lives in another account and changes only through CI. See [ADR 0001](decisions/0001-gates-outside-the-agent.md).

**What it costs.** Two accounts instead of one, and an AWS Organizations setup if there is none. A CI pipeline for production deploys ([Deploy with GitHub Actions](https://docs.aws.amazon.com/amplify/latest/userguide/build-with-amplifygen3-github-actions.html)). Some speed: "deploy to production" is no longer one sentence to the agent but a merge.

## 6. Validation before production

| Question | Answer, and where it comes from |
|---|---|
| Does the AWS CLI include `amplifygen3`? | **Yes.** `aws amplifygen3 help` lists it on CLI 2.43.7 (measured). |
| Can the CLI be installed without root? | **Yes.** `install --install-dir ~/.local/aws-cli --bin-dir ~/.local/bin` (measured). |
| Does the skill install only for the agent you use? | **No.** By default it installs to every detected agent: 3 directories, 7 agents named in the output (measured). |
| Does the workstation's default runtime meet the requirement? | **No.** Node 22.19 by default; the documentation asks for 24 or later (measured). |
| Does every dangerous operation prompt? | **No.** `access-control disable` and `app edit --backend remove --allow-destroy` do not (AWS documentation and skill reference). |
| Is production reachable from the agent's credentials? | **No, by design**, once the sandbox account is the only one the agent signs in to. |

**Limits.** No app was created or deployed: there are no numbers for deploy time, cost or the IAM actions a deploy calls. The first deploy in the sandbox account will add them to this case.

## 7. Audit findings

| # | Pattern | What would have happened | Severity | Correction |
|---|---|---|---|---|
| 1 | The confirmation for a destructive action lives in the agent's conversation | A misunderstood "yes", or a prompt injected into a README the agent reads, deploys to production or deletes a backend: the CLI only waits for `--yes`, which the agent itself adds | High | Production in another account; the agent never holds its credentials |
| 2 | A typo in an identifier creates a resource instead of failing | `deploy --app my-ap` creates a new app and its IAM roles without asking, and writes no `amplify.jsonc` (skill reference) | High | Commit `amplify.jsonc`; tell the agent not to pass `--app`; budget alarm and a weekly `app list` in the sandbox |
| 3 | Some destructive commands do not prompt at all | `access-control disable` makes every deployment of an environment public; `app edit --backend remove --allow-destroy` deletes databases, backups and users, both without a question | High | Same as 1; review these two by name in the agent's instructions |
| 4 | A global installer writes into every tool it detects | The skill landed in 3 directories for 7 agents, 6 of them not the one being set up | Medium | Install with `--agent`; list skill directories after every install |
| 5 | Runtime requirements drift from the workstation's default | Node 22 by default, 24 required; and Amplify's build and server code always run on Node.js 24, ignoring `.nvmrc` and `engines` (skill reference `troubleshooting-build.md`) | Low | Develop and test on Node 24; pin it per project on the workstation, knowing the cloud will not read the pin; never change the global default for one tool |
| 6 | A private-network hop changes every outbound path | With a network connector attached, the build, npm and the app's own backend URL leave through the VPC; a subnet without a NAT route breaks all three (skill reference) | Medium | Check the NAT route and outbound 443 before `network connect` |
| 7 | A cleanup can report success and leave resources behind | An operator role conditioned on `ec2:ManagedResourceOperator` lets `network delete` succeed while the network interfaces stay and block their security groups (skill reference) | Medium | Condition the delete on `ec2:Vpc`, as the reference says; check interfaces after a delete |

## 8. Execution

What was run on the workstation, in order, on 11 December 2026:

```bash
# AWS CLI v2, in the user's home
curl -fsSL https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip -o awscliv2.zip
unzip -q awscliv2.zip
./aws/install --install-dir ~/.local/aws-cli --bin-dir ~/.local/bin --update
aws --version                      # aws-cli/2.43.7
aws amplifygen3 help               # create, deploy, local, backend, ...

# the skill (prefer --agent to target one tool)
aws agent-toolkit add-skill --skill-name aws-amplify

# Node 24 next to the default, without changing it
nvm install 24
```

What remains, and who does it:

1. The account owner creates the sandbox account and a budget alarm.
2. The person runs `aws login` (or `aws sso login`) **into the sandbox account only** and checks it with `aws sts get-caller-identity`.
3. First prompt to the agent, in an app folder: "Deploy my app to Amplify and give me the preview URL." The agent runs `create` then `deploy` and returns the `Visit:` URL.
4. Production: a CI workflow in the production account, from the main branch.
5. Clean-up of the sandbox app: `aws amplifygen3 app delete --app <name> --yes`, after a yes; integrations are deleted apart.

## 9. A method you can reuse

1. **List what the agent can do**, from the tool's own reference, not from its marketing page. Mark the commands that create, delete, publish or change access.
2. **For each one, find what enforces the gate**: the agent's instructions, the CLI, IAM, or an account boundary.
3. **Move every gate that protects production or data to IAM or to an account boundary.** Leave the chat confirmation in place as friction, not as the control.
4. **Give the agent its own credentials** and nothing else on that shell.
5. **Install agent tooling per agent**, and list what it wrote.
6. **Write down what you have not measured** and the alarm that covers it until you do.

Checklist for your own platform:

- [ ] The agent's credentials cannot reach the production account.
- [ ] Production deploys come only from CI, from a reviewed branch.
- [ ] Commands that do not prompt are named in the agent's instructions.
- [ ] A budget alarm exists in every account the agent can reach.
- [ ] Configuration files that pin identities (`amplify.jsonc`) are committed.
- [ ] Skill directories are inventoried after each install.
- [ ] Runtime versions are pinned per project.
- [ ] Private-network egress (NAT, outbound 443) is checked before connecting.

## Appendix A · Day-2 numbers that matter

| Number | Value | Source |
|---|---|---|
| Operations that need a yes | 10 | AWS documentation, "confirmation" list |
| Of those, commands with no prompt at all | 2 | AWS documentation and skill reference |
| Exit code of a command waiting for confirmation in CI mode | `252` | skill reference `agent-workflows.md` |
| Node.js required | 24 or later | AWS documentation |
| Function timeout | 60 s (Next.js middleware 10 s) | skill reference `troubleshooting-runtime.md` |
| Request body limit | 6 MB | skill reference `troubleshooting-runtime.md` |
| Build time limit | 60 min on most accounts; 15 or 30 on some new ones | skill reference `troubleshooting-runtime.md` |
| Skill size | 98 reference files, 972 KiB | measured |

## Appendix B · Further reading

Official documentation first:

- [Deploy with AI coding agents](https://docs.aws.amazon.com/amplify/latest/userguide/deploy-with-ai-agents.html), the page this case starts from.
- [Tutorial: Deploy a website](https://docs.aws.amazon.com/amplify/latest/userguide/getting-started.html) · [Backend](https://docs.aws.amazon.com/amplify/latest/userguide/deploy-backend.html) · [Environment variables and secrets](https://docs.aws.amazon.com/amplify/latest/userguide/environment-variables.html) · [CLI reference](https://docs.aws.amazon.com/amplify/latest/userguide/aws-cli-support-chapter.html) · [Frameworks](https://docs.aws.amazon.com/amplify/latest/userguide/frameworks.html)
- [AWS service integrations](https://docs.aws.amazon.com/amplify/latest/userguide/integrations.html) · [Custom domains](https://docs.aws.amazon.com/amplify/latest/userguide/custom-domains.html) · [Deploy with GitHub Actions](https://docs.aws.amazon.com/amplify/latest/userguide/build-with-amplifygen3-github-actions.html) · [Monitor your app](https://docs.aws.amazon.com/amplify/latest/userguide/monitoring-overview.html)
- [Installing the AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) · [Amplify pricing](https://aws.amazon.com/amplify/pricing/)
- [Organizing your AWS environment using multiple accounts](https://docs.aws.amazon.com/whitepapers/latest/organizing-your-aws-environment/organizing-your-aws-environment.html) · [Service control policies](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps.html)
- [Amazon Lightsail containers](https://docs.aws.amazon.com/lightsail/latest/userguide/amazon-lightsail-container-services.html), where the skill sends one always-on container.
- [Finch](https://runfinch.com/), the open-source container runtime the local backend can use instead of Docker · [Claude Code skills](https://code.claude.com/docs/en/skills)

## Glossary

- **Agent skill:** a folder of instructions and references an AI agent loads when a request matches it.
- **CI mode:** the CLI's non-interactive mode; a question becomes exit code `252` and the flag that answers it.
- **Gate:** a point where an action needs approval. *Friction* if only the tool's instructions enforce it; a *boundary* if IAM or an account does.
- **Network connector:** an Amplify resource that sends an environment's outbound traffic through one of your VPCs.
- **Operator role:** the IAM role the network connector assumes to create network interfaces in your subnets; you own it.
- **Preview environment:** the default target of `aws amplifygen3 deploy`; production needs `--env production`.
- **Sandbox account:** an AWS account with no production data, where mistakes cost only money and time.
