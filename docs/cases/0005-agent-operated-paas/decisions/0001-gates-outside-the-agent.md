# ADR 0001 · Keep production and destroy gates in IAM, not in the agent

- **Status:** accepted, before the first deploy
- **Date:** 2026-12
- **Case:** [0005](../README.md)

## Context

- AWS Amplify Gen 3 can be operated by an AI coding agent through the `aws-amplify` skill and the `aws amplifygen3` CLI.
- The documentation lists 10 operations that need the person's confirmation; the CLI enforces that only by exiting `252` until `--yes` is added, which the agent does after a yes. Two of those operations do not prompt at all.
- The agent acts with whatever credentials the AWS CLI on its shell holds.
- No deploy has been measured yet: cost, deploy time and the IAM actions of a deploy are unknown.

## Options

1. **One account, gate in the chat** (the documented default). No setup. Exposure: every production deploy and backend deletion is one misread answer or one injected instruction away.
2. **One account, IAM denies on the agent's role.** Cheaper than two accounts. Exposure: depends on knowing the service's IAM actions and resource names for each environment, which this review has not read yet; a missing deny is silent.
3. **Two accounts: sandbox for the agent, production for CI.** Cost: an AWS Organizations setup, a CI pipeline, one merge per production change. Exposure: the agent cannot reach production whatever it does.

## Decision

Option 3. The agent signs in only to the sandbox account and deploys preview environments there; production is deployed by a CI role from reviewed merges. Option 2 is added inside the sandbox once a deploy shows which IAM actions the service calls.

## Consequences

- Positive: production and its data are out of the agent's reach by construction; the chat confirmation stays as friction; the sandbox can be wiped without a review.
- Negative: two accounts to pay for and watch; "deploy to production" is a merge, not a sentence; the sandbox can still grow cost unnoticed.
- Required: a budget alarm in the sandbox; `amplify.jsonc` committed; the two non-prompting commands named in the agent's instructions; credentials for the production account never present on a shell an agent uses.
