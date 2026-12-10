#!/usr/bin/env python3
"""Fail if a case, a blog post or a diagram breaks the platform-casebook format.

The format is described in skills/casebook-post/references/format.md. This script is
the executable version of that document: run it with `make structure` (also part of
`make check` and CI). It prints one line per problem and exits 1 if there is any.
"""
import glob
import os
import re
import sys

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
DOCS = os.path.join(ROOT, "docs")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from svgkit import ALLOWED_HEX  # noqa: E402

problems = []


def bad(path, msg):
    problems.append(f"{os.path.relpath(path, ROOT)}: {msg}")


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


CASE_HEADINGS = [
    "## 1. Executive summary", "## 2. Situation", "## 3. Constraints", "## 4. Analysis",
    "## 5. Decision", "## 6. Validation", "## 7. Audit findings", "## 8. Execution",
    "## 9. A method you can reuse", "## Glossary",
]
ADR_PARTS = ["- **Status:**", "## Context", "## Options", "## Decision", "## Consequences"]
GUIDE_SECTIONS = ["problem", "decision", "findings", "method"]
POST_KEYS = ["title", "date", "slug", "series", "part", "case", "categories"]
TAKEAWAY = "## What to take to your own platform"


def check_svg(path):
    s = read(path)
    root = re.search(r"<svg\b[^>]*>", s)
    if not root:
        return bad(path, "not an SVG")
    tag = root.group(0)
    for need, why in [('role="img"', "role=\"img\""), ("viewBox=", "a viewBox")]:
        if need not in tag:
            bad(path, f"root <svg> needs {why}")
    if re.search(r'\swidth="', tag) or re.search(r'\sheight="', tag):
        bad(path, "root <svg> must not fix width/height (scales with its container)")
    if "<title" not in s or "<desc" not in s:
        bad(path, "needs <title> and <desc> (accessibility, and what search engines read)")
    if "prefers-color-scheme: dark" not in s:
        bad(path, "needs the dark-mode block: build it with svgkit.svg()")
    off = sorted({h.lower() for h in re.findall(r"#[0-9a-fA-F]{3,6}\b", s)} - ALLOWED_HEX)
    if off:
        bad(path, f"colours outside the palette: {', '.join(off)}")
    if s.count('class="fo"') > 3:
        bad(path, f'{s.count(chr(34) + "fo" + chr(34))} focal (class="fo") shapes: at most 2, plus a legend swatch')


def check_case(cdir):
    name = os.path.basename(cdir)
    num = name[:4]
    readme = os.path.join(cdir, "README.md")
    guide = os.path.join(cdir, "guide.html")
    if not os.path.isfile(readme):
        return bad(cdir, "missing README.md (the audit report)")
    r = read(readme)
    if not r.startswith(f"# Case {num} · "):
        bad(readme, f'first line must be "# Case {num} · <outcome as a sentence>"')
    for need in ["**Who this is for:**", "**What you need first:**", "**Type:**", "](guide.html)",
                 '!!! tip "Read next"']:
        if need not in r:
            bad(readme, f"missing {need}")
    pos = -1
    for h in CASE_HEADINGS:
        m = re.search(r"^" + re.escape(h), r[pos + 1:], re.M)
        if not m:
            bad(readme, f'missing or out of order: "{h}"')
        else:
            pos = pos + 1 + m.start()
    if "| # | Pattern |" not in r:
        bad(readme, 'audit findings must be a table starting "| # | Pattern |"')

    adrs = sorted(glob.glob(os.path.join(cdir, "decisions", "[0-9][0-9][0-9][0-9]-*.md")))
    if not adrs:
        bad(cdir, "needs at least one ADR in decisions/NNNN-<decision>.md")
    for adr in adrs:
        a = read(adr)
        for part in ADR_PARTS:
            if part not in a:
                bad(adr, f"missing {part}")
        if "decisions/" + os.path.basename(adr) not in r:
            bad(readme, f"does not link its ADR {os.path.basename(adr)}")

    ddir = os.path.join(cdir, "diagrams")
    svgs = sorted(glob.glob(os.path.join(ddir, "*.svg")))
    if not svgs:
        bad(cdir, "needs diagrams/*.svg")
    if not os.path.isfile(os.path.join(ddir, "_src", "build.py")):
        bad(cdir, "needs diagrams/_src/build.py (diagrams are generated, never hand-edited)")
    for s in svgs:
        check_svg(s)

    if not os.path.isfile(guide):
        bad(cdir, "missing guide.html (the training handout)")
        g = ""
    else:
        g = read(guide)
        for need, why in [('<html lang="en">', 'lang="en"'), ('<meta name="description"', "a meta description"),
                          ("<nav", "a <nav> of sections"), ("CC BY 4.0", "the licence line in the footer")]:
            if need not in g:
                bad(guide, f"needs {why}")
        for sid in GUIDE_SECTIONS:
            if f'id="{sid}"' not in g:
                bad(guide, f'needs a section with id="{sid}"')
        if re.search(r"<script[^>]+src=", g):
            bad(guide, "no external scripts: the handout must work offline except for fonts")
        for src in re.findall(r'<img[^>]+src="([^"]+)"', g):
            if not src.startswith("diagrams/") or not os.path.isfile(os.path.join(cdir, src)):
                bad(guide, f"image {src} must be an existing diagrams/*.svg of this case")
    used = r + g
    for s in svgs:
        if "diagrams/" + os.path.basename(s) not in used:
            bad(s, "orphan diagram: not used by the report nor the handout")
    for ref in re.findall(r"\]\((diagrams/[^)]+)\)", r):
        if not os.path.isfile(os.path.join(cdir, ref)):
            bad(readme, f"broken diagram link {ref}")

    rel = f"cases/{name}/README.md"
    for path, need, what in [
        (os.path.join(ROOT, "mkdocs.yml"), rel, "nav entry"),
        (os.path.join(DOCS, "cases", "README.md"), f"{name}/README.md", "row in the cases table"),
        (os.path.join(DOCS, "README.md"), rel, "row in the home page table"),
        (os.path.join(ROOT, "README.es.md"), f"Caso {num}", "Spanish summary"),
        (os.path.join(ROOT, "CHANGELOG.md"), f"Case {num}", "changelog entry"),
    ]:
        if need not in read(path):
            bad(path, f"case {num} has no {what}")


def front_matter(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None, text
    meta, key = {}, None
    for line in m.group(1).splitlines():
        if re.match(r"^\s+-\s+", line) and key:
            meta.setdefault(key, []).append(line.split("-", 1)[1].strip())
        elif ":" in line and not line.startswith(" "):
            key, val = line.split(":", 1)
            key = key.strip()
            val = val.strip().strip('"')
            meta[key] = val if val else []
    return meta, text[m.end():]


def check_post(path, cases):
    fname = os.path.basename(path)
    m = re.match(r"^(\d{4})-([a-z0-9-]+)\.md$", fname)
    if not m:
        return bad(path, "file name must be NNNN-<slug>.md")
    num, slug = m.groups()
    meta, body = front_matter(read(path))
    if meta is None:
        return bad(path, "missing front matter")
    for k in POST_KEYS:
        if not meta.get(k):
            bad(path, f"front matter needs {k}")
    if meta.get("slug") and meta["slug"] != slug:
        bad(path, f"slug {meta['slug']} must match the file name ({slug})")
    if meta.get("series") and meta["series"] != "platform-casebook":
        bad(path, "series must be platform-casebook")
    if meta.get("part") and meta["part"] != str(int(num)):
        bad(path, f"part must be {int(num)} (the file number)")
    if meta.get("date") and not re.match(r"^\d{4}-\d{2}-\d{2}$", str(meta["date"])):
        bad(path, "date must be YYYY-MM-DD")
    case = meta.get("case")
    cdir = next((c for c in cases if os.path.basename(c).startswith(f"{case}-")), None) if case else None
    if case and not cdir:
        bad(path, f"case {case} does not exist in docs/cases/")
    lines = [ln for ln in body.splitlines()]
    first = next((ln for ln in lines if ln.strip()), "")
    if not first.startswith("# "):
        bad(path, "body must start with the H1 title")
    if f"*Part {int(num)} of the platform-casebook series.*" not in body:
        bad(path, f'missing the series line "*Part {int(num)} of the platform-casebook series.*"')
    if "<!-- more -->" not in body:
        bad(path, "missing <!-- more --> after the hook paragraph")
    else:
        hook = body.split("<!-- more -->")[0]
        hook = re.sub(r"^#.*$|^\*Part .*$", "", hook, flags=re.M)
        if len(hook.split()) > 120:
            bad(path, f"hook before <!-- more --> has {len(hook.split())} words: at most 120")
    figs = re.findall(r"!\[[^\]]+\]\((\.\./\.\./cases/[^)]+\.svg)\)", body)
    if not figs:
        bad(path, "needs at least one diagram: ![alt text](../../cases/<case>/diagrams/<name>.svg)")
    for f in figs:
        if not os.path.isfile(os.path.normpath(os.path.join(os.path.dirname(path), f))):
            bad(path, f"diagram {f} does not exist")
    h2 = re.findall(r"^## ", body, re.M)
    if not 3 <= len(h2) <= 6:
        bad(path, f"{len(h2)} H2 sections: use 3 to 6, the last one '{TAKEAWAY[3:]}'")
    if TAKEAWAY not in body:
        bad(path, f'missing "{TAKEAWAY}"')
    if cdir:
        link = f"blog/posts/{fname}"
        if link not in read(os.path.join(cdir, "README.md")):
            bad(os.path.join(cdir, "README.md"), f'"Read next" block must link the post {link}')
        if link not in read(os.path.join(DOCS, "cases", "README.md")):
            bad(os.path.join(DOCS, "cases", "README.md"), f"the case row must list the post {link}")
        closing = f"Full case, written as an audit report: [Case {case}](../../cases/{os.path.basename(cdir)}/README.md)."
        if not body.rstrip().endswith(closing):
            bad(path, f'must end with: {closing}')
    words = len(re.sub(r"```.*?```", "", body, flags=re.S).split())
    if words > 1200:
        bad(path, f"{words} words: a post is at most 1200; the detail belongs in the case")
    return int(num)


def main():
    cases = sorted(d for d in glob.glob(os.path.join(DOCS, "cases", "*")) if os.path.isdir(d))
    for c in cases:
        if not re.match(r"^\d{4}-[a-z0-9-]+$", os.path.basename(c)):
            bad(c, "case folder must be NNNN-<slug>")
            continue
        check_case(c)
    parts = []
    for p in sorted(glob.glob(os.path.join(DOCS, "blog", "posts", "*.md"))):
        n = check_post(p, cases)
        if n:
            parts.append(n)
    if parts and sorted(parts) != list(range(1, len(parts) + 1)):
        bad(os.path.join(DOCS, "blog", "posts"), f"post numbers must run 1..N without gaps: {sorted(parts)}")
    for md in glob.glob(os.path.join(DOCS, "**", "*.md"), recursive=True) + \
            glob.glob(os.path.join(DOCS, "**", "*.html"), recursive=True):
        if os.sep + "templates" + os.sep in md:
            continue
        for i, line in enumerate(read(md).splitlines(), 1):
            if re.search(r"\b(TODO|TBD|FIXME)\b", line):
                bad(md, f"line {i}: unfinished placeholder")
    if problems:
        print("check-structure: the casebook format is not met:")
        for p in problems:
            print("  - " + p)
        sys.exit(1)
    print(f"check-structure: OK ({len(cases)} cases, {len(parts)} posts)")


if __name__ == "__main__":
    main()
