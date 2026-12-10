#!/usr/bin/env python3
"""Scaffold a new case or blog post in platform-casebook, already numbered.

  new.py case --slug scale-in-and-upgrade --title "Shrinking a cluster without..." --adr-slug migrate-first --adr-title "Migrate before upgrading"
  new.py post --slug two-drains --case 0001 --title "Two drains instead of seventeen"

Scaffolds contain TODO markers; `make structure` fails until every one is replaced.
"""
import argparse
import datetime
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DOCS = os.path.join(ROOT, "docs")


def render(asset, dest, values):
    with open(os.path.join(ASSETS, asset), encoding="utf-8") as fh:
        text = fh.read()
    for k, v in values.items():
        text = text.replace("{{" + k + "}}", v)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.exists(dest):
        sys.exit(f"refusing to overwrite {os.path.relpath(dest, ROOT)}")
    with open(dest, "w", encoding="utf-8") as fh:
        fh.write(text)
    print("  created", os.path.relpath(dest, ROOT))


def next_number(pattern):
    nums = [int(m.group(1)) for p in glob.glob(pattern)
            if (m := re.match(r"^(\d{4})-", os.path.basename(p)))]
    return max(nums, default=0) + 1


def slug_ok(s):
    if not re.match(r"^[a-z0-9]+(-[a-z0-9]+)*$", s):
        sys.exit(f"slug must be lowercase-with-dashes: {s}")
    return s


def case(a):
    num = f"{next_number(os.path.join(DOCS, 'cases', '*')):04d}"
    cdir = os.path.join(DOCS, "cases", f"{num}-{slug_ok(a.slug)}")
    v = {"NUM": num, "TITLE": a.title, "ADR_SLUG": slug_ok(a.adr_slug), "ADR_TITLE": a.adr_title,
         "MONTH": datetime.date.today().strftime("%Y-%m")}
    print(f"case {num}:")
    render("case-README.md", os.path.join(cdir, "README.md"), v)
    render("adr.md", os.path.join(cdir, "decisions", f"0001-{a.adr_slug}.md"), v)
    render("guide.html", os.path.join(cdir, "guide.html"), v)
    render("diagram-build.py", os.path.join(cdir, "diagrams", "_src", "build.py"), v)
    print(f"""
Still to do by hand (make structure checks every one):
  - mkdocs.yml nav: cases/{num}-{a.slug}/README.md and its ADR
  - docs/cases/README.md and docs/README.md: one row each
  - README.es.md: a "## Caso {num} · ..." summary in Spanish
  - CHANGELOG.md: "Case {num}: ..." under a new version
  - make diagrams, then replace every TODO""")


def post(a):
    cdir = next(iter(glob.glob(os.path.join(DOCS, "cases", f"{a.case}-*"))), None)
    if not cdir:
        sys.exit(f"case {a.case} does not exist: write the case first, the post derives from it")
    part = next_number(os.path.join(DOCS, "blog", "posts", "*.md"))
    v = {"TITLE": a.title.replace('"', "'"), "DATE": a.date, "SLUG": slug_ok(a.slug), "PART": str(part),
         "CASE": a.case, "CASE_DIR": os.path.basename(cdir)}
    print(f"post {part}:")
    render("post.md", os.path.join(DOCS, "blog", "posts", f"{part:04d}-{a.slug}.md"), v)
    print("\nReplace every TODO, pick a diagram of the case, then: make check && make serve")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="kind", required=True)
    c = sub.add_parser("case")
    c.add_argument("--slug", required=True)
    c.add_argument("--title", required=True, help="the outcome, as a sentence")
    c.add_argument("--adr-slug", required=True)
    c.add_argument("--adr-title", required=True)
    b = sub.add_parser("post")
    b.add_argument("--slug", required=True)
    b.add_argument("--case", required=True, help="4-digit case number the post derives from")
    b.add_argument("--title", required=True)
    b.add_argument("--date", default=datetime.date.today().isoformat())
    a = p.parse_args()
    case(a) if a.kind == "case" else post(a)


if __name__ == "__main__":
    main()
