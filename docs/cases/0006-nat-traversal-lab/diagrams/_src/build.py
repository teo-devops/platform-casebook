"""Diagrams for case 0006. Regenerate with: make diagrams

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


# --- lab topology: the two paths a packet can take ----------------------------------
t = zone(20, 40, 280, 250, "LAN A") + zone(320, 40, 320, 250, "THE INTERNET") + zone(660, 40, 280, 250, "LAN B")
# connectors first, boxes on top
t += '<line x1="136" y1="216" x2="178" y2="216" class="ln" marker-end="#AH"/>'
t += '<line x1="822" y1="216" x2="780" y2="216" class="ln" marker-end="#AH"/>'
t += '<path d="M230,176 V112 Q230,104 238,104 H398" class="ln" stroke-dasharray="5 4" marker-end="#AH"/>'
t += '<path d="M728,176 V112 Q728,104 720,104 H562" class="ln" stroke-dasharray="5 4" marker-end="#AH"/>'
t += label(240, 160, "RELAY · +20 ms")
t += '<line x1="282" y1="232" x2="676" y2="232" class="la" marker-end="#AA"/>'
t += label(372, 250, "DIRECT · IF BOTH NATS LET IT IN", accent=True)
t += node(40, 176, "client-a", "tailscaled", w=96, h=80)
t += node(180, 176, "nat-a", "iptables", w=100, h=80, sub2="easy·hard·fwd")
t += node(400, 64, "Coordination", "Headscale", w=160, h=80, sub2="+ DERP + STUN")
t += node(678, 176, "nat-b", "iptables", w=100, h=80, sub2="easy·hard·fwd")
t += node(824, 176, "client-b", "tailscaled", w=96, h=80)
t += ('<text x="20" y="318" class="s">Every packet is WireGuard-encrypted end to end; the relay forwards it '
      'without being able to read it. The only question is which way it goes.</text>')
svg(OUT, "lab-topology", 960, 330, "The lab: two nodes behind two NAT routers",
    "Two Tailscale nodes, each behind its own NAT router, reach each other either directly between the routers "
    "or through a relay that sits 20 ms away; a coordination server tells each node how to reach the other.", t)


# --- the scenario matrix -------------------------------------------------------------
# (nat-a, nat-b, router INPUT, direct runs, total runs, median RTT)
ROWS = [
    ("easy", "easy", "drop", 3, 3, "&lt;1 ms"),
    ("easy", "easy", "accept", 0, 3, "41 ms"),
    ("easy", "hard", "drop", 0, 3, "41 ms"),
    ("hard", "easy", "drop", 0, 3, "41 ms"),
    ("hard", "hard", "drop", 0, 3, "41 ms"),
    ("fwd", "hard", "drop", 13, 13, "&lt;1 ms"),
    ("hard", "fwd", "drop", 5, 13, "mixed"),
    ("noudp", "easy", "drop", 0, 3, "41 ms"),
    ("noudp", "noudp", "drop", 0, 3, "41 ms"),
]
cols = [("nat-a", 30), ("nat-b", 120), ("router INPUT", 210), ("one dot per run", 350), ("median RTT", 560)]
m = ''
for name, x in cols:
    m += f'<text x="{x}" y="44" class="lbl">{name.upper()}</text>'
y0, rh = 78, 30
for i, (a, b, inp, ok, n, rtt) in enumerate(ROWS):
    y = y0 + i * rh
    m += f'<line x1="20" y1="{y - 20}" x2="660" y2="{y - 20}" class="rule"/>'
    cls = "m at" if inp == "accept" else "m"
    for (_, x), v in zip(cols[:3], (a, b, inp)):
        m += f'<text x="{x}" y="{y}" class="{cls}">{v}</text>'
    # one dot per run: filled = direct, dashed = relayed
    for k in range(n):
        m += f'<circle cx="{356 + k * 13}" cy="{y - 4}" r="4.5" class="{"ink" if k < ok else "gone"}"/>'
    m += f'<text x="560" y="{y}" class="{cls}">{rtt}</text>'
yl = y0 + len(ROWS) * rh
m += f'<line x1="20" y1="{yl - 20}" x2="660" y2="{yl - 20}" class="rule"/>'
m += f'<circle cx="27" cy="{yl + 4}" r="5" class="ink"/><text x="40" y="{yl + 8}" class="s">direct</text>'
m += f'<circle cx="107" cy="{yl + 4}" r="5" class="gone"/><text x="120" y="{yl + 8}" class="s">relayed</text>'
m += (f'<text x="20" y="{yl + 34}" class="s at">Same NATs, same nodes: only the routers\' own '
      f'INPUT policy changed, and the direct path disappeared.</text>')
svg(OUT, "scenario-matrix", 680, yl + 50, "Nine scenarios: which ones went direct",
    "Direct paths appeared only when both NATs were easy and the routers dropped unsolicited input, or when one "
    "side forwarded a UDP port; one hard NAT, blocked UDP or a router that accepted unsolicited input left the "
    "nodes on the relay at about 41 ms.", m)


# --- the mechanism: why an open INPUT chain breaks hole punching -----------------------
c = ''
steps = [
    ("1 · B's probe arrives", "at router A's public port", "before A has sent anything"),
    ("2 · Router A accepts it", "INPUT policy: ACCEPT", "conntrack entry confirmed"),
    ("3 · A's client sends", "needs that same tuple", "Linux picks a new port"),
    ("4 · B answers the old port", "no mapping matches", "dropped: relay for good"),
]
for i, (name, s1, s2) in enumerate(steps):
    x = 20 + i * 235
    if i:
        c += f'<line x1="{x - 27}" y1="94" x2="{x - 3}" y2="94" class="ln" marker-end="#AH"/>'
    c += node(x, 50, name, s1, cls="fo" if i == 1 else "box", w=205, h=88, sub2=s2)
c += '<path d="M357,138 V181 Q357,189 365,189 H418" class="la" marker-end="#AA"/>'
c += node(420, 160, "With INPUT: DROP", "the probe dies before conntrack confirms it", w=460, h=58)
c += ('<text x="20" y="250" class="s">Dropping unsolicited input on the router keeps the public port free: '
      'the client keeps it, and the next probes from both sides meet.</text>')
svg(OUT, "conntrack-collision", 960, 268, "How an open router INPUT chain breaks hole punching",
    "A peer's early probe accepted by the router itself creates a connection-tracking entry that collides with the "
    "mapping the router's own client needs next, so Linux assigns another public port and the peer's packets no "
    "longer match; dropping unsolicited input on the router avoids the collision.", c)
