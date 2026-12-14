# Changelog

## 0.9.0 — 2026-12-14

- Case 0007: a tailnet policy that proves its own boundaries. Deny by default, 8 grants, 7 tags
  and 37 tests in Git, checked locally, by the vendor's GitOps action and with real traffic
  between 9 nodes; one widened grant caught by both checks on the same 2 cases; six findings
  (report, ADR, training handout, three diagrams).
- Lab: tailnet policy as code, enforced by real nodes (`labs/tailnet-policy-as-code`).
- Blog: "A boundary is a test, not a rule" (part 8) and "The harness said 1/1" (part 9), case 0007.

## 0.8.0 — 2026-12-13

- Case 0006: when a mesh VPN goes direct. Two Tailscale nodes behind Linux NAT routers and a
  Headscale coordination server, nine network scenarios measured in containers; a router that
  accepts unsolicited input kept two easy NATs on the relay (0 of 3 against 3 of 3); five
  findings (report, ADR, training handout, three diagrams).
- Lab: mesh VPN NAT traversal, measured in containers (`labs/mesh-vpn-nat-traversal`).
- Blog: "The router decided, not the NAT" (part 6) and "Measure the path, not the
  reachability" (part 7), case 0006.

## 0.7.0 — 2026-12-11

- Case 0005: AI agents deploying to the cloud. AWS Amplify Gen 3 operated through the
  `aws-amplify` agent skill, reviewed before the first deploy; seven findings; production and
  destroy gates moved from the agent's chat to an account boundary (report, ADR, training
  handout, two diagrams).
- Blog: "The agent is not the gate" (part 5, case 0005).

## 0.6.0 — 2026-12-10

- Case 0004: bare-metal Kubernetes versus Proxmox. Eight identical servers split between a
  reconciled shared cluster (Argo CD) and self-service VMs and k3s clusters (Terraform, Ansible,
  GitLab CI), compared by blast radius; nine findings; the 5 / 3 → 3 / 5 rebalance planned
  (report, ADR, training handout, three diagrams).
- Blog: "Bare metal or Proxmox is the wrong question" (part 4, case 0004).

## 0.5.0 — 2026-12-10

- Case 0003: Python environments for data work. A notebook server that would not start traced to
  the system interpreter; workstation audit with eight findings; one environment per project with
  uv, tools installed once, one lockfile from notebook to CI, pipelines, training and serving
  (report, ADR, training handout, four diagrams, ecosystem map, video script in Spanish).
- Runbook: Python workstation audit and clean-up.
- Blog: "Your notebook does not start because of the interpreter, not Jupyter" (part 3, case 0003).

## 0.4.0 — 2026-12-10

- Case 0002: backup target and restore. Three backup stacks scored against eight criteria
  (report, ADR, training handout, three diagrams), contrasted with the open-source Velero tooling
  and the Proxmox Backup Server design in the related repositories.
- Case 0001: appendix B, the backup diagram and the backup paragraph of the handout move to case 0002.
- Blog part 2, the Velero runbook and the SeaweedFS lab now belong to case 0002.

## 0.3.0 — 2026-12-10

- Blog: "A backup you have never restored is a hypothesis" (part 2, case 0001).
- Case 0001: appendix B, where the backups land (dedicated storage, MinIO status and maintained
  alternatives, immutable second copy), with a new diagram, also in the training handout.
- Runbook: Velero coverage check, monthly restore test, move to a new object store.
- Lab: Velero 1.19 on SeaweedFS 4.57 with a measured backup, restore test and restore.
- Each case opens with a "Read next" block (posts, runbooks, labs) and the cases index lists
  the posts of each case; `make structure` requires both for every post.

## 0.2.0 — 2026-12-10

- Skill `casebook-post`: procedure, format spec, scaffolds (`make new-case`, `make new-post`) and
  `svgkit` for diagrams.
- `make structure` (in `make check` and CI) enforces the format of cases, posts and diagrams.
- Case 0001 diagrams are now generated from `diagrams/_src/build.py` (`make diagrams`).
- Post 1 follows the post format: diagrams from the case and the closing section.

## 0.1.0 — 2026-12-11

- Case 0001: scale-in and control-plane-only upgrade (report, ADR, training handout, diagrams).
- Runbooks: go / no-go, scale-in with replicated storage, control-plane-only upgrade, Longhorn live upgrade.
- Lab: kubeadm control-plane-only upgrade on kind with Cilium and no kube-proxy.
- Blog: "Two drains instead of seventeen".
- Templates: audit report, ADR, runbook.
