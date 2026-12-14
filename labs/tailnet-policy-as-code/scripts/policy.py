#!/usr/bin/env python3
"""Local tool for policy.hujson. Standard library only.

    policy.py check  [FILE] [--strict]   repository rules + the "tests" block, locally
    policy.py cases  [FILE]              the tests as single cases (for scripts/probe.sh)
    policy.py render [FILE] --admin U    JSON for Headscale: group:admins = [U], no "tests"

`check` does not replace the vendor's own test (the GitOps action in CI): it
evaluates the subset of the syntax this policy uses and refuses to judge the rest
("not evaluable locally") instead of giving a false green.

Syntax reference: https://tailscale.com/kb/1337/policy-syntax and
https://tailscale.com/docs/reference/syntax/grants
"""
import argparse
import json
import re
import sys
from dataclasses import dataclass, field

DEFAULT_FILE = "policy.hujson"


# ---------------------------------------------------------------------------
# HuJSON: JSON with comments (// and /* */) and trailing commas.
# ---------------------------------------------------------------------------
class HuJSONError(ValueError):
    pass


@dataclass
class Item:
    """A list element, and whether a comment came right before it."""
    value: object
    commented: bool
    line: int


class _Parser:
    def __init__(self, text):
        self.s = text
        self.i = 0
        self.saw_comment = False  # a comment since the last value

    def line(self, pos=None):
        return self.s.count("\n", 0, self.i if pos is None else pos) + 1

    def err(self, msg):
        raise HuJSONError(f"line {self.line()}: {msg}")

    def ws(self):
        s = self.s
        while self.i < len(s):
            c = s[self.i]
            if c in " \t\r\n":
                self.i += 1
            elif s.startswith("//", self.i):
                j = s.find("\n", self.i)
                self.i = len(s) if j < 0 else j + 1
                self.saw_comment = True
            elif s.startswith("/*", self.i):
                j = s.find("*/", self.i + 2)
                if j < 0:
                    self.err("unterminated /* comment")
                self.i = j + 2
                self.saw_comment = True
            else:
                break

    def value(self):
        self.ws()
        if self.i >= len(self.s):
            self.err("unexpected end of file")
        c = self.s[self.i]
        if c == "{":
            return self.obj()
        if c == "[":
            return self.arr()
        if c == '"':
            return self.string()
        m = re.compile(r"-?\d+(\.\d+)?([eE][+-]?\d+)?|true|false|null").match(self.s, self.i)
        if not m:
            self.err(f"unexpected value: {self.s[self.i:self.i + 20]!r}")
        self.i = m.end()
        return json.loads(m.group(0))

    def string(self):
        m = re.compile(r'"(?:[^"\\\n]|\\.)*"').match(self.s, self.i)
        if not m:
            self.err("unterminated string")
        self.i = m.end()
        return json.loads(m.group(0))

    def obj(self):
        self.i += 1
        out = {}
        while True:
            self.ws()
            if self.s.startswith("}", self.i):
                self.i += 1
                return out
            if not self.s.startswith('"', self.i):
                self.err("expected a quoted key")
            k = self.string()
            if k in out:
                self.err(f"duplicate key: {k}")
            self.ws()
            if not self.s.startswith(":", self.i):
                self.err(f"missing ':' after {k!r}")
            self.i += 1
            out[k] = self.value()
            self.ws()
            if self.s.startswith(",", self.i):
                self.i += 1
            elif not self.s.startswith("}", self.i):
                self.err("expected ',' or '}'")

    def arr(self):
        self.i += 1
        out = []
        while True:
            self.saw_comment = False
            self.ws()
            if self.s.startswith("]", self.i):
                self.i += 1
                return out
            commented, line = self.saw_comment, self.line()
            out.append(Item(self.value(), commented, line))
            self.ws()
            if self.s.startswith(",", self.i):
                self.i += 1
            elif not self.s.startswith("]", self.i):
                self.err("expected ',' or ']'")


def _plain(v):
    if isinstance(v, Item):
        return _plain(v.value)
    if isinstance(v, dict):
        return {k: _plain(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_plain(x) for x in v]
    return v


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def parse(text):
    """Return (the policy as plain dicts/lists, the policy with Items in its lists)."""
    p = _Parser(text)
    raw = p.value()
    p.ws()
    if p.i != len(text):
        p.err("content after the end of the document")
    if not isinstance(raw, dict):
        raise HuJSONError("the policy must be an object")
    return _plain(raw), raw


# ---------------------------------------------------------------------------
# Local evaluation of the subset this policy uses
# ---------------------------------------------------------------------------
class NotEvaluable(Exception):
    pass


@dataclass
class Who:
    tags: set = field(default_factory=set)
    user: str | None = None
    groups: set = field(default_factory=set)


def identity(src, pol):
    if src.startswith("tag:"):
        return Who(tags={src})
    if src.startswith("group:"):
        members = pol.get("groups", {}).get(src)
        if not members:
            raise NotEvaluable(f"group without members: {src}")
        return Who(user=members[0], groups={g for g, m in pol.get("groups", {}).items() if members[0] in m})
    if "@" in src:
        return Who(user=src, groups={g for g, m in pol.get("groups", {}).items() if src in m})
    raise NotEvaluable(f"test source not evaluable locally: {src}")


def src_matches(entry, who):
    if entry == "*":
        return True
    if entry.startswith("tag:"):
        return entry in who.tags
    if entry.startswith("group:"):
        return entry in who.groups
    if entry == "autogroup:member":
        return who.user is not None and not who.tags
    if entry == "autogroup:tagged":
        return bool(who.tags)
    if "@" in entry:
        return entry == who.user
    raise NotEvaluable(f"grant src not evaluable locally: {entry}")


def dst_matches(entry, dst_tag):
    if entry == "*":
        return True
    if entry.startswith("tag:"):
        return entry == dst_tag
    if entry == "autogroup:tagged":
        return True
    if entry in ("autogroup:self", "autogroup:member") or entry.startswith("group:") or "@" in entry:
        return False  # user destinations: a tag is never one of them
    raise NotEvaluable(f"grant dst not evaluable locally: {entry}")


def _in_range(spec, port):
    if spec == "*":
        return True
    a, _, b = spec.partition("-")
    return int(a) <= port <= int(b or a)


def ip_allows(ip, proto, port):
    """proto None = TCP or UDP (as in Tailscale's tests); 'icmp' uses port 0."""
    for e in ip:
        if e == "*":
            return True
        if ":" in e:
            p, spec = e.split(":", 1)
            if proto == "icmp":
                if p == "icmp":
                    return True
                continue
            if (proto is None and p in ("tcp", "udp")) or p == proto:
                if _in_range(spec, port):
                    return True
            continue
        if not re.fullmatch(r"\d+(-\d+)?", e):
            raise NotEvaluable(f"grant ip not evaluable locally: {e}")
        if proto == "icmp":  # a bare port implies TCP, UDP and ICMP
            return True
        if proto in (None, "tcp", "udp") and _in_range(e, port):
            return True
    return False


def allowed(pol, src, dst, proto):
    tag, _, port = dst.rpartition(":")
    if not tag.startswith("tag:"):
        raise NotEvaluable(f"test destination not evaluable locally: {dst}")
    who = identity(src, pol)
    for g in pol.get("grants", []):
        if any(src_matches(s, who) for s in g.get("src", [])) and \
           any(dst_matches(d, tag) for d in g.get("dst", [])) and \
           ip_allows(g.get("ip", []), proto, int(port)):
            return True
    return False


def cases(pol):
    for t in pol.get("tests", []):
        for kind in ("accept", "deny"):
            for dst in t.get(kind, []):
                yield t["src"], t.get("proto"), dst, kind == "accept"


# ---------------------------------------------------------------------------
# Repository rules
# ---------------------------------------------------------------------------
def lint(pol, raw, strict):
    errors, warnings = [], []
    known = set(pol.get("tagOwners", {}))
    groups = set(pol.get("groups", {}))

    def ref(x, where):
        for tok in re.findall(r"(?<![\w-])(tag:[A-Za-z][A-Za-z0-9-]*|group:[A-Za-z0-9-]+)", x):
            if tok.startswith("tag:") and tok not in known:
                errors.append(f"{where}: {tok} is not in tagOwners")
            if tok.startswith("group:") and tok not in groups:
                errors.append(f"{where}: {tok} is not in groups")

    if pol.get("acls") != []:
        errors.append('"acls": [] is missing (without that section Tailscale applies "allow all")')
    for tag, owners in pol.get("tagOwners", {}).items():
        if not re.fullmatch(r"tag:[A-Za-z][A-Za-z0-9-]*", tag):
            errors.append(f"tagOwners: invalid tag name: {tag}")
        for o in owners:
            ref(o, f"tagOwners[{tag}]")
    for item in raw.get("grants", []):
        g, where = _plain(item), f"grant on line {item.line}"
        for k in ("src", "dst", "ip"):
            if not isinstance(g.get(k), list) or not g[k]:
                errors.append(f"{where}: '{k}' must be a non-empty list")
        if not item.commented:
            errors.append(f"{where}: no comment saying why it exists")
        if "*" in g.get("src", []) or "*" in g.get("dst", []):
            errors.append(f"{where}: '*' in src or dst opens the whole tailnet")
        for x in g.get("src", []) + g.get("dst", []):
            ref(x, where)
    for t in pol.get("tests", []):
        ref(t.get("src", ""), "test")
        for d in t.get("accept", []) + t.get("deny", []):
            ref(d, f"test from {t.get('src')}")
    # Every grant to a tag has at least one "accept" test that uses it.
    accepted = {(t["src"], d.rpartition(":")[0]) for t in pol.get("tests", []) for d in t.get("accept", [])}
    for item in raw.get("grants", []):
        g = _plain(item)
        for d in g.get("dst", []):
            if d.startswith("tag:") and not any((s, d) in accepted for s in g.get("src", [])):
                errors.append(f"grant on line {item.line}: {g['src']} → {d} has no accept test")
    if "TODO" in json.dumps(pol):
        (errors if strict else warnings).append("TODO values left (filled in when the policy is applied)")
    return errors, warnings


def cmd_check(path, strict):
    try:
        pol, raw = parse(_read(path))
    except (OSError, HuJSONError) as e:
        print(f"✗ {path}: {e}")
        return 1
    errors, warnings = lint(pol, raw, strict)
    ok = fail = 0
    for src, proto, dst, want in cases(pol):
        try:
            got = allowed(pol, src, dst, proto)
        except NotEvaluable as e:
            errors.append(f"test {src} → {dst}: {e}")
            continue
        if got == want:
            ok += 1
        else:
            fail += 1
            errors.append(f"test {src} → {dst}{' (' + proto + ')' if proto else ''}: "
                          f"expected {'allowed' if want else 'denied'}, got {'allowed' if got else 'denied'}")
    for w in warnings:
        print(f"! {w}")
    for e in errors:
        print(f"✗ {e}")
    n_grants = len(pol.get("grants", []))
    print(f"{'✓' if not errors else '✗'} {path}: {n_grants} grants, {len(pol.get('tagOwners', {}))} tags, "
          f"{ok}/{ok + fail} test cases as expected, locally")
    return 1 if errors else 0


def cmd_cases(path):
    pol, _ = parse(_read(path))
    for src, proto, dst, want in cases(pol):
        tag, _, port = dst.rpartition(":")
        print(f"{src}\t{proto or 'tcp'}\t{tag}\t{port}\t{'accept' if want else 'deny'}")
    return 0


def cmd_render(path, admin):
    pol, _ = parse(_read(path))
    pol = dict(pol)
    pol["groups"] = {g: [admin] for g in pol.get("groups", {})}
    pol.pop("tests", None)  # Headscale does not document this section; the lab runs these cases
    json.dump(pol, sys.stdout, indent=2)
    print()
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("file", nargs="?", default=DEFAULT_FILE)
    c.add_argument("--strict", action="store_true", help="TODO values count as errors (before applying)")
    k = sub.add_parser("cases")
    k.add_argument("file", nargs="?", default=DEFAULT_FILE)
    r = sub.add_parser("render")
    r.add_argument("file", nargs="?", default=DEFAULT_FILE)
    r.add_argument("--admin", required=True, help="Headscale user that stands in for group:admins (e.g. admin@)")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        return cmd_check(a.file, a.strict)
    if a.cmd == "cases":
        return cmd_cases(a.file)
    return cmd_render(a.file, a.admin)


if __name__ == "__main__":
    sys.exit(main())
