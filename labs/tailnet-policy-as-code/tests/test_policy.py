"""Tests for scripts/policy.py.   python3 -m unittest discover -s tests"""
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import policy  # noqa: E402

REAL = os.path.join(os.path.dirname(HERE), "policy.hujson")

BASE = """{
  // header comment
  "groups": {"group:admins": ["me@example.com"],},
  "tagOwners": {"tag:a": ["group:admins"], "tag:b": ["group:admins"]},
  "acls": [],
  "grants": [
    // admins to tag:a over SSH
    {"src": ["group:admins"], "dst": ["tag:a"], "ip": ["tcp:22"]},
    /* tag:b talks to tag:b */
    {"src": ["tag:b"], "dst": ["tag:b"], "ip": ["*"]},
  ],
  "tests": [
    {"src": "group:admins", "accept": ["tag:a:22"], "deny": ["tag:a:80", "tag:b:22"]},
    {"src": "tag:b", "accept": ["tag:b:9999"], "deny": ["tag:a:22"]},
  ],
}"""


def run_check(text, strict=False):
    with tempfile.NamedTemporaryFile("w", suffix=".hujson", delete=False) as f:
        f.write(text)
    out = io.StringIO()
    try:
        with redirect_stdout(out):
            code = policy.cmd_check(f.name, strict)
    finally:
        os.unlink(f.name)
    return code, out.getvalue()


class HuJSON(unittest.TestCase):
    def test_comments_and_trailing_commas(self):
        pol, _ = policy.parse('{"a": [1, 2,], /* x */ "b": "c // not a comment",}')
        self.assertEqual(pol, {"a": [1, 2], "b": "c // not a comment"})

    def test_list_items_know_if_commented(self):
        _, raw = policy.parse('{"l": [\n// reason\n{"x": 1},\n{"y": 2}]}')
        self.assertEqual([i.commented for i in raw["l"]], [True, False])

    def test_errors_carry_a_line(self):
        with self.assertRaisesRegex(policy.HuJSONError, "line 2"):
            policy.parse('{"a": 1,\n "a": 2}')
        with self.assertRaises(policy.HuJSONError):
            policy.parse('{"a": /* unterminated }')


class Evaluation(unittest.TestCase):
    def setUp(self):
        self.pol, _ = policy.parse(BASE)

    def test_grant_opens_exactly_its_port(self):
        self.assertTrue(policy.allowed(self.pol, "group:admins", "tag:a:22", None))
        self.assertFalse(policy.allowed(self.pol, "group:admins", "tag:a:23", None))
        self.assertFalse(policy.allowed(self.pol, "group:admins", "tag:a:22", "udp"))

    def test_star_allows_everything_including_icmp(self):
        self.assertTrue(policy.allowed(self.pol, "tag:b", "tag:b:0", "icmp"))

    def test_icmp_needs_icmp_or_a_bare_port(self):
        self.assertFalse(policy.ip_allows(["tcp:22"], "icmp", 0))
        self.assertTrue(policy.ip_allows(["icmp:*"], "icmp", 0))
        self.assertTrue(policy.ip_allows(["443"], "icmp", 0))  # a bare port implies ICMP

    def test_ranges(self):
        self.assertTrue(policy.ip_allows(["tcp:8000-8010"], None, 8005))
        self.assertFalse(policy.ip_allows(["tcp:8000-8010"], None, 8011))

    def test_unknown_syntax_is_not_guessed(self):
        pol = dict(self.pol, grants=[{"src": ["autogroup:shared"], "dst": ["tag:a"], "ip": ["*"]}])
        with self.assertRaises(policy.NotEvaluable):
            policy.allowed(pol, "group:admins", "tag:a:22", None)


class Rules(unittest.TestCase):
    def test_base_passes(self):
        code, out = run_check(BASE)
        self.assertEqual(code, 0, out)

    def test_a_broken_rule_fails_its_test(self):
        # The exercise: open tag:b → tag:a and watch its test fail.
        broken = BASE.replace('"dst": ["tag:b"], "ip": ["*"]', '"dst": ["tag:b", "tag:a"], "ip": ["*"]')
        code, out = run_check(broken)
        self.assertEqual(code, 1)
        self.assertIn("tag:b → tag:a:22: expected denied, got allowed", out)

    def test_missing_acls_is_an_error(self):
        code, out = run_check(BASE.replace('"acls": [],', ""))
        self.assertEqual(code, 1)
        self.assertIn('"acls": []', out)

    def test_grant_without_comment_is_an_error(self):
        code, out = run_check(BASE.replace("// admins to tag:a over SSH", ""))
        self.assertEqual(code, 1)
        self.assertIn("no comment saying why", out)

    def test_unknown_tag_is_an_error(self):
        code, out = run_check(BASE.replace('"accept": ["tag:a:22"]', '"accept": ["tag:a:22", "tag:z:1"]'))
        self.assertEqual(code, 1)
        self.assertIn("tag:z is not in tagOwners", out)

    def test_grant_without_accept_test_is_an_error(self):
        code, out = run_check(BASE.replace('"accept": ["tag:b:9999"], ', ""))
        self.assertEqual(code, 1)
        self.assertIn("has no accept test", out)

    def test_wildcard_src_is_an_error(self):
        code, out = run_check(BASE.replace('"src": ["tag:b"]', '"src": ["*"]'))
        self.assertEqual(code, 1)
        self.assertIn("opens the whole tailnet", out)

    def test_todo_warns_and_strict_fails(self):
        text = BASE.replace("me@example.com", "TODO-login@github")
        self.assertEqual(run_check(text)[0], 0)
        self.assertEqual(run_check(text, strict=True)[0], 1)

    def test_autogroup_self_is_not_read_as_a_group(self):
        text = BASE.replace('"dst": ["tag:a"]', '"dst": ["tag:a", "autogroup:self"]')
        code, out = run_check(text)
        self.assertEqual(code, 0, out)


class RealPolicy(unittest.TestCase):
    def test_repository_policy_passes(self):
        code, out = run_check(policy._read(REAL))
        self.assertEqual(code, 0, out)

    def test_render_for_headscale_drops_tests_and_sets_admin(self):
        out = io.StringIO()
        with redirect_stdout(out):
            policy.cmd_render(REAL, "admin@")
        import json
        pol = json.loads(out.getvalue())
        self.assertNotIn("tests", pol)
        self.assertEqual(pol["groups"]["group:admins"], ["admin@"])


if __name__ == "__main__":
    unittest.main()
