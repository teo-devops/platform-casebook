# Changelog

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
