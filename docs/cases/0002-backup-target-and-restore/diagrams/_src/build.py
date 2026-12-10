"""Diagrams for case 0002. Regenerate with: make diagrams

One svg(...) call per diagram. Keep each one at density 4/10: at most 9 nodes,
12 connectors and 2 focal (class="fo") elements. Text classes: t (names), m (mono
sublabels), s (sentences), lbl (eyebrows); add " at" for accent text.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "skills", "casebook-post", "scripts"))
from svgkit import node, svg  # noqa: E402

OUT = os.path.dirname(HERE)

def zone(x, y, w, h, text):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" class="box2"/>'
            f'<rect x="{x + 12}" y="{y - 8}" width="{len(text) * 7 + 12}" height="16" class="mask"/>'
            f'<text x="{x + 18}" y="{y + 4}" class="lbl">{text}</text>')


k = zone(20, 40, 280, 290, "CLUSTER") + zone(360, 40, 280, 290, "DEDICATED STORAGE") + zone(700, 40, 280, 290, "OFF-SITE, OTHER ADMIN")
# connectors first, boxes on top
k += '<path d="M280,104 H322 Q330,104 330,112 V132 Q330,140 338,140 H378" class="ln" marker-end="#AH"/>'
k += '<line x1="280" y1="184" x2="378" y2="184" class="ln" marker-end="#AH"/>'
k += '<line x1="620" y1="164" x2="718" y2="164" class="ln" marker-end="#AH"/>'
k += '<rect x="632" y="140" width="76" height="16" class="mask"/><text x="670" y="152" text-anchor="middle" class="lbl">COPY ONLY</text>'
k += '<path d="M500,212 V256 Q500,264 492,264 H282" class="ln" stroke-dasharray="5 4" marker-end="#AH"/>'
k += '<rect x="342" y="236" width="104" height="16" class="mask"/><text x="394" y="248" text-anchor="middle" class="lbl">RESTORE TEST</text>'
k += node(40, 76, "Velero", "schedules · Kopia uploader", w=240, h=56)
k += node(40, 156, "etcd snapshot", "cp-1, before each window", w=240, h=56)
k += node(40, 236, "Restore test", "scratch namespace, monthly", cls="fo", w=240, h=56)
k += node(380, 116, "Primary object store", "SeaweedFS, Garage or NAS S3", w=240, h=96, sub2="versioned · lifecycle expiry")
k += node(720, 116, "Off-site copy", "object lock, governance", cls="fo", w=240, h=96, sub2="Velero never writes here")
k += ('<text x="20" y="356" class="s">Each zone is a failure domain: one disk failure, one admin mistake or one stolen key '
      'must not reach two of them.</text>')
svg(OUT, "backup-architecture", 1000, 372, "Where the backups land",
    "Velero and the etcd snapshots write to a dedicated object store on its own hardware; a copy job pushes to an "
    "off-site bucket with object lock that Velero never writes to, and a monthly test restores into a scratch namespace.", k)


# --- today: everything in one failure domain -------------------------------------------
b = '<rect x="20" y="40" width="600" height="200" rx="8" class="box2"/>'
b += '<rect x="32" y="32" width="236" height="16" class="mask"/><text x="38" y="44" class="lbl at">ONE PLATFORM, ONE ADMIN, ONE KEY</text>'
b += '<line x1="280" y1="112" x2="378" y2="112" class="ln" marker-end="#AH"/>'
b += '<rect x="292" y="88" width="72" height="16" class="mask"/><text x="328" y="100" text-anchor="middle" class="lbl">WEEKLY</text>'
b += node(40, 72, "Kubernetes cluster", "Velero, list of namespaces", w=240, h=80, sub2="file-system backup, Kopia")
b += node(380, 72, "MinIO in a VM", "community edition, archived", cls="fo", w=220, h=80, sub2="one server, one disk set")
b += '<text x="40" y="196" class="s">No copy outside the platform · no restore ever run · nobody chose the 7-day RPO</text>'
svg(OUT, "backup-today", 640, 260, "Backups today: one failure domain",
    "Velero writes weekly volume backups to a single MinIO server in a virtual machine on the same platform, "
    "with no second copy and no restore test.", b)

# --- scorecard: three stacks against the same criteria ---------------------------------
rows = [
    ("Coverage is automatic", ["n", "n", "y"]),
    ("Data RPO of one day or less", ["n", "n", "y"]),
    ("Store on its own hardware", ["p", "p", "y"]),
    ("Store still receives fixes", ["n", "n", "y"]),
    ("Encrypted with your own key", ["p", "n", "y"]),
    ("TLS to the store", ["p", "n", "y"]),
    ("Second copy, off-site and immutable", ["n", "n", "n"]),
    ("Restore tested on a schedule", ["n", "n", "y"]),
]
cols = ["Production cluster", "Kubernetes-Backup-Tool", "pve-platform-iac"]
subs = ["case 0001", "+ minIO-docker", "PBS on SeaweedFS"]
x0, cw, y0, rh = 300, 150, 92, 30
c = ''
for j, (name, sub) in enumerate(zip(cols, subs)):
    cx = x0 + j * cw + cw / 2
    c += f'<text x="{cx}" y="44" text-anchor="middle" class="t">{name}</text>'
    c += f'<text x="{cx}" y="62" text-anchor="middle" class="m">{sub}</text>'
for i, (label, cells) in enumerate(rows):
    y = y0 + i * rh
    c += f'<line x1="20" y1="{y - 18}" x2="{x0 + 3 * cw}" y2="{y - 18}" class="rule"/>'
    shared = all(v == "n" for v in cells)  # the gap every stack has: the focal row
    c += f'<text x="20" y="{y}" class="{"s at" if shared else "s"}">{label}</text>'
    for j, v in enumerate(cells):
        cx = x0 + j * cw + cw / 2
        cls = {"y": "ink", "p": "mut", "n": "gone"}[v]
        c += f'<circle cx="{cx}" cy="{y - 4}" r="7" class="{cls}"/>'
yl = y0 + len(rows) * rh + 6
c += f'<line x1="20" y1="{yl - 24}" x2="{x0 + 3 * cw}" y2="{yl - 24}" class="rule"/>'
c += f'<circle cx="27" cy="{yl}" r="6" class="ink"/><text x="40" y="{yl + 4}" class="s">yes</text>'
c += f'<circle cx="87" cy="{yl}" r="6" class="mut"/><text x="100" y="{yl + 4}" class="s">partly, or not verified</text>'
c += f'<circle cx="267" cy="{yl}" r="6" class="gone"/><text x="280" y="{yl + 4}" class="s">no</text>'
svg(OUT, "scorecard", x0 + 3 * cw + 20, yl + 24, "Three backup stacks, same eight criteria",
    "The production cluster and the open-source Velero tooling miss most criteria; the Proxmox layer meets all but one, "
    "and none of the three keeps a second, off-site, immutable copy.", c)
