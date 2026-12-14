"""Diagrams for case 0007. Regenerate with: make diagrams

One svg(...) call per diagram. Keep each one at density 4/10: at most 9 nodes,
12 connectors and 2 focal (class="fo") elements. Text classes: t (names), m (mono
sublabels), s (sentences), lbl (eyebrows); add " at" for accent text.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "skills", "casebook-post", "scripts"))
from svgkit import label, node, svg  # noqa: E402

OUT = os.path.dirname(HERE)


def zone(x, y, w, h, text):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" class="box2"/>'
            f'<rect x="{x + 12}" y="{y - 8}" width="{len(text) * 7 + 12}" height="16" class="mask"/>'
            f'<text x="{x + 18}" y="{y + 4}" class="lbl">{text}</text>')


# --- the pipeline: where a policy change is checked before it applies --------------------
p = zone(20, 40, 640, 150, "PULL REQUEST") + zone(680, 40, 260, 150, "MAIN") + zone(20, 220, 640, 130, "LAB, ON DEMAND")
p += '<line x1="178" y1="116" x2="214" y2="116" class="ln" marker-end="#AH"/>'
p += '<line x1="396" y1="116" x2="444" y2="116" class="la" marker-end="#AA"/>'
p += '<line x1="626" y1="116" x2="714" y2="116" class="ln" marker-end="#AH"/>'
p += label(640, 104, "MERGE")
p += '<path d="M306,160 V282 H426" class="ln" stroke-dasharray="5 4" marker-end="#AH"/>'
p += node(34, 72, "policy.hujson", "8 grants · 7 tags", w=144, h=88, sub2="37 tests")
p += node(216, 72, "Local check", "rules + 37 cases", cls="fo", w=180, h=88, sub2="no account, ~1 s")
p += node(446, 72, "Vendor test", "GitOps action", w=180, h=88, sub2="action: test")
p += node(716, 72, "Apply", "GitOps action", w=200, h=88, sub2="action: apply")
p += node(428, 238, "Headscale + 9 nodes", "one node per tag", w=212, h=88, sub2="37 cases, real traffic")
p += ('<text x="40" y="262" class="s">The same file, loaded into a</text>'
      '<text x="40" y="280" class="s">self-hosted coordination server:</text>'
      '<text x="40" y="298" class="s">every test case is tried as a</text>'
      '<text x="40" y="316" class="s">real connection between nodes.</text>')
p += ('<text x="20" y="378" class="s at">A change that breaks a boundary fails the local check '
      'and never reaches the vendor, let alone the tailnet.</text>')
svg(OUT, "policy-pipeline", 960, 392, "Where a tailnet policy change is checked before it applies",
    "A pull request runs the repository's rules and all 37 test cases locally, then the vendor's own test; "
    "merging applies the policy. On demand, a lab loads the same file into Headscale and tries every case "
    "with real traffic between nine nodes.", p)


# --- the access map: who reaches what -------------------------------------------------------
TAGS = [("tag:hypervisor", "22 · 8006 · icmp"), ("tag:router", "22 · icmp"), ("tag:docker", "443"),
        ("tag:k8s", "443"), ("tag:k8s-operator", "443"), ("tag:lab", "all · and lab ↔ lab")]
a = zone(320, 40, 620, 440, "SERVERS: NO GRANT FROM ONE TO ANOTHER")
a += node(30, 210, "Operator", "group:admins", w=170, h=88, sub2="+ own devices")
yy = 68
for i, (tag, ports) in enumerate(TAGS):
    y = yy + i * 60
    a += f'<path d="M200,254 C260,254 270,{y + 22} 340,{y + 22}" class="ln" marker-end="#AH"/>'
    a += f'<rect x="344" y="{y}" width="200" height="44" rx="6" class="box"/>'
    a += f'<text x="360" y="{y + 27}" class="t">{tag}</text>'
    a += f'<text x="560" y="{y + 27}" class="m">{ports}</text>'
yc = yy + len(TAGS) * 60
a += f'<path d="M200,254 C260,254 270,{yc + 22} 340,{yc + 22}" class="la" marker-end="#AA"/>'
a += f'<rect x="344" y="{yc}" width="200" height="44" rx="6" class="fo"/>'
a += f'<text x="360" y="{yc + 27}" class="t">tag:cloud</text>'
a += f'<text x="560" y="{yc + 27}" class="m at">22 · icmp, and it reaches nothing</text>'
a += ('<text x="20" y="508" class="s">Grants only add access. The boundaries ("the cloud VM never reaches '
      'home") cannot be written as rules: they are tests.</text>')
svg(OUT, "access-map", 960, 524, "Who reaches what in the tailnet",
    "Only the operator has grants towards servers, each with its ports; no server has a grant towards another. "
    "The public cloud VM is reachable over SSH and reaches nothing; lab nodes only reach each other.", a)


# --- the exercise: one widened grant, seen by both checks -----------------------------------
ROWS = [("Policy as merged", "local check", 0), ("", "real nodes", 0),
        ("Cloud VM added to the", "local check", 2), ("hypervisor grant", "real nodes", 2)]
e = ''
for name, x in (("POLICY", 30), ("CHECKED BY", 230), ("ONE DOT PER TEST CASE (37)", 360)):
    e += f'<text x="{x}" y="44" class="lbl">{name}</text>'
y0, rh = 80, 34
for i, (pol, by, bad) in enumerate(ROWS):
    y = y0 + i * rh
    if i % 2 == 0:
        e += f'<line x1="20" y1="{y - 22}" x2="900" y2="{y - 22}" class="rule"/>'
    if pol:
        e += f'<text x="30" y="{y}" class="{"t" if i % 2 == 0 else "s"}">{pol}</text>'
    e += f'<text x="230" y="{y}" class="m">{by}</text>'
    for k in range(37):
        cx = 366 + k * 13
        if k >= 37 - bad:
            e += f'<circle cx="{cx}" cy="{y - 4}" r="5" class="acc"/>'
        else:
            e += f'<circle cx="{cx}" cy="{y - 4}" r="4.5" class="ink"/>'
    e += f'<text x="900" y="{y}" text-anchor="end" class="m{" at" if bad else ""}">{37 - bad}/37</text>'
yl = y0 + len(ROWS) * rh
e += f'<line x1="20" y1="{yl - 22}" x2="900" y2="{yl - 22}" class="rule"/>'
e += f'<circle cx="27" cy="{yl + 4}" r="4.5" class="ink"/><text x="40" y="{yl + 8}" class="s">as the test expects</text>'
e += f'<circle cx="187" cy="{yl + 4}" r="5" class="acc"/><text x="200" y="{yl + 8}" class="s">contradicts the test</text>'
e += (f'<text x="20" y="{yl + 36}" class="s at">The same 2 cases (cloud VM → hypervisor :22 and :8006) fail '
      f'locally and are allowed on the nodes.</text>')
svg(OUT, "exercise-result", 920, yl + 52, "One widened grant, caught by both checks",
    "With the policy as merged, all 37 test cases hold both in the local check and on real nodes. With the cloud "
    "VM's tag added to the hypervisor grant, the same 2 cases fail locally and are allowed on the nodes.", e)
