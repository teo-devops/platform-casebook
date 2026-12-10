---
name: casebook-post
description: Write and publish a new case or blog post in platform-casebook (teo-devops/platform-casebook) with the same structure, diagrams, HTML handout and publication flow every time. Use it whenever the user wants to add an article, post, case study, caso, artículo, entrada del blog or publicación to the casebook or blog, turn a real infrastructure change into a public case, add diagrams to one, or publish it to GitHub Pages. Not for editing the IaC repos themselves.
---

# casebook-post

Every piece in platform-casebook looks and reads the same: an anonymised **case** written as an
audit report, a **training handout** (`guide.html`) with generated SVG diagrams, and short **blog
posts** that derive from a case. This skill is the procedure; `make check` is the enforcement.
If the two disagree, the checker wins: fix the skill.

Full specification: [references/format.md](references/format.md). Read it before writing.

## Rule zero: a post never comes first

A post is one idea taken from a case. If the material is not in a case yet, write the case
first (or extend an existing one), then the post. A case can have several posts.

## Rule one: anonymise before the first word

Nothing that identifies an employer, a client, a person, a host, an IP or an internal repo.
Nodes become `cp-1`, `worker-1…`; teams become "team A–E"; numbers stay only where they explain
a decision, preferably relative (54 % → 89 %).

1. List every name the source material contains (company, clients, projects, hosts, people,
   networks, internal repos, ticket and MR numbers).
2. Add the missing ones, one extended regex per line, to `~/.config/platform-casebook/forbidden.txt`
   (outside the repo, never committed) and refresh the CI secret:
   `grep -v '^\s*$' ~/.config/platform-casebook/forbidden.txt | gh secret set FORBIDDEN_TERMS -R teo-devops/platform-casebook`
3. `make forbidden` must say OK on the tree **and** on git history. A term that reached history
   is a rewrite, so check before each commit, not before the push.

## Procedure

Work on a branch: `case/NNNN-<slug>` or `post/NNNN-<slug>`. Commit messages: Conventional Commits,
description in Spanish (`docs: caso 0002, …`), identity "Mateo Gil" with the GitHub noreply email.

### A. New case

1. `make new-case SLUG=<slug> TITLE="<outcome as a sentence>" ADR_SLUG=<slug> ADR_TITLE="<decision>"`
   creates `docs/cases/NNNN-<slug>/` with `README.md`, `decisions/0001-*.md`, `guide.html` and
   `diagrams/_src/build.py`, all full of TODO markers.
2. Write `README.md` **in this order** (the checker enforces it): executive summary → situation →
   constraints → analysis → decision (link the ADR, say what it costs) → validation before
   production → audit findings as **patterns** (table `| # | Pattern | What would have happened |
   Severity | Correction |`) → execution → a method you can reuse (steps + checklist) →
   appendices → glossary. Right after the handout link, a `!!! tip "Read next"` block with the
   case's posts, runbooks and labs.
3. Write the ADR: Status, Date, Context, Options, Decision, Consequences.
4. Diagrams: load the `diagram-design` skill to choose the visual type, then draw each one as a
   `svg(...)` call in `diagrams/_src/build.py` using `skills/casebook-post/scripts/svgkit.py`.
   Never hand-edit an SVG: `make diagrams` regenerates them. Density 4/10, at most 2 focal
   elements, palette only from svgkit. Render and look at them (see *Verify*).
5. `guide.html`: same story as the report, for a room. Keep the scaffold's CSS and section ids
   (`problem`, `decision`, `findings`, `method` are mandatory). Every diagram goes in the report or
   in the handout; orphans fail the check.
6. If the case produced operational knowledge, add generic **runbooks** (`docs/runbooks/`,
   Symptom / Who / Expected result, gates, checks, rollback) and, when something must be seen to
   be believed, a **lab** (`labs/<name>/` with a Makefile that runs end to end, documented in
   `docs/labs/`). Run the lab before publishing.
7. Register the case: `mkdocs.yml` nav, `docs/cases/README.md`, `docs/README.md`,
   `README.es.md` (`## Caso NNNN · …`, a Spanish summary) and `CHANGELOG.md` (new minor version).

### B. New blog post

1. `make new-post SLUG=<slug> CASE=<NNNN> TITLE="<title>"` creates
   `docs/blog/posts/NNNN-<slug>.md` numbered after the last post.
2. Anatomy (enforced): front matter (`title, date, slug, series, part, case, categories`) →
   H1 → `*Part N of the platform-casebook series.*` → hook of at most 120 words →
   `<!-- more -->` → at least one diagram **from the case** → 2 to 5 sections whose headings are
   sentences → `## What to take to your own platform` → last line
   `Full case, written as an audit report: [Case NNNN](../../cases/NNNN-…/README.md).`
   At most 1200 words: detail belongs in the case.
3. Make it reachable from its case: add it to the case's `!!! tip "Read next"` block and to the
   case's row in `docs/cases/README.md` (Blog posts column). If the post added material to the
   case (an appendix, a runbook, a lab), say so in the case's executive summary and in the
   "Read next" block too. The checker refuses a post its case does not link.
4. Add the post under the current version in `CHANGELOG.md`.

### Voice

English, plain and exact. Numbers instead of adjectives ("2 drains instead of 17", not "far
fewer"). One idea per post. Findings are patterns that happen anywhere, never blame. Every claim
about a tool is something measured, read in its docs or reproduced in a lab, and the case says
which. Define each term where it first appears.

## Verify

```bash
make diagrams      # regenerate every SVG from _src/build.py
make check         # shellcheck, yamllint, no Mermaid, forbidden terms, structure, strict site build
make serve         # read it as a visitor: http://127.0.0.1:8000/platform-casebook/
```

Look at the diagrams, not just the checks: render them with headless Chrome
(`google-chrome --headless=new --screenshot=… --window-size=1100,…` on a page with one `<img>`
per SVG) and read the PNG. Text overflowing a box or crossing an arrow is a bug.

## Publish

1. Push the branch and open a PR (`gh pr create`); CI runs the same `make check` with the
   forbidden list from the secret.
2. Merge when green (only when the user asks). The `pages` workflow deploys `main`.
3. Confirm it is live: `curl -s -o /dev/null -w '%{http_code}'` on
   `https://teo-devops.github.io/platform-casebook/blog/<slug>/` and, for a case,
   `…/cases/NNNN-<slug>/` and `…/cases/NNNN-<slug>/guide.html`: all `200`.
4. If the case touches what platform-proxmox, pve-platform-iac or rpi-k3s-homelab cover,
   offer a small `docs/…` PR there that links back to it, in that repo's language.
