# Cases

Every case follows the same structure ([template](../templates/audit-report.md)): executive summary, situation, constraints, analysis, decision, validation, audit findings, execution and a method you can reuse.

Cases are anonymised: names, addresses and organisations are replaced, and figures are kept only where they explain a decision.

| # | Case | Outcome | Blog posts |
|---|---|---|---|
| [0001](0001-scale-in-and-cp-only-upgrade/README.md) | Shrink a 5-node bare-metal cluster to 3 and move the API server 1.30 → 1.33 | 2 drains instead of 17; a kube-proxy regression caught in rehearsal; 7 plan defects fixed before execution | [Two drains instead of seventeen](../blog/posts/0001-two-drains-instead-of-seventeen.md) |
| [0002](0002-backup-target-and-restore/README.md) | Three backup stacks (Velero on MinIO in production, open-source Velero tooling, Proxmox Backup Server on SeaweedFS) scored against eight criteria; Velero moved off an archived MinIO | 8 findings; one maintained S3 on dedicated hardware plus an immutable off-site copy; a namespace restored and verified in 9 s | [A backup you have never restored is a hypothesis](../blog/posts/0002-backups-you-have-restored.md) |
| [0003](0003-python-environments/README.md) | A notebook server that would not start, traced to the system interpreter: one environment per project, tools installed once, one lockfile from notebook to production | 7 → 0 packages in the system interpreter; 1 tool moved at the same version; 8 dead references removed; 8 findings | [Your notebook does not start because of the interpreter, not Jupyter](../blog/posts/0003-the-interpreter-not-jupyter.md) |
| [0004](0004-bare-metal-vs-proxmox/README.md) | Same eight servers, two control models: a reconciled bare-metal Kubernetes cluster for shared services and self-service Proxmox VMs for projects, compared by blast radius | 9 findings; split 5 / 3 by who changes what; a rebalance to 3 / 5 planned that raises assignable VM memory from ~130 to ~215 GiB | [Bare metal or Proxmox is the wrong question](../blog/posts/0004-who-changes-what.md) |
| [0005](0005-agent-operated-paas/README.md) | An AI agent can deploy to the cloud, but the gates that matter must live outside the agent: AWS Amplify Gen 3 operated by an agent skill, reviewed before the first deploy | 7 findings, 2 high; production and destroy gates moved from the chat to an account boundary; install measured, deploy pending | [The agent is not the gate](../blog/posts/0005-the-agent-is-not-the-gate.md) |
