# Cases

Every case follows the same structure ([template](../templates/audit-report.md)): executive summary, situation, constraints, analysis, decision, validation, audit findings, execution and a method you can reuse.

Cases are anonymised: names, addresses and organisations are replaced, and figures are kept only where they explain a decision.

| # | Case | Outcome | Blog posts |
|---|---|---|---|
| [0001](0001-scale-in-and-cp-only-upgrade/README.md) | Shrink a 5-node bare-metal cluster to 3 and move the API server 1.30 → 1.33; put the backups on their own failure domain | 2 drains instead of 17; a kube-proxy regression caught in rehearsal; 7 plan defects fixed before execution; restore measured on SeaweedFS | [Two drains instead of seventeen](../blog/posts/0001-two-drains-instead-of-seventeen.md) · [A backup you have never restored is a hypothesis](../blog/posts/0002-backups-you-have-restored.md) |
