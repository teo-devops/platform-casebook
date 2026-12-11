"""Diagrams for case 0005. Regenerate with: make diagrams

One svg(...) call per diagram. Keep each one at density 4/10: at most 9 nodes,
12 connectors and 2 focal (class="fo") elements. Text classes: t (names), m (mono
sublabels), s (sentences), lbl (eyebrows); add " at" for accent text.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "skills", "casebook-post", "scripts"))
from svgkit import label, node, svg  # noqa: E402,F401

OUT = os.path.dirname(HERE)


def zone(x, y, w, h, text, accent=False):
    cls = "lbl at" if accent else "lbl"
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" class="box2"/>'
            f'<rect x="{x + 12}" y="{y - 8}" width="{len(text) * 7 + 12}" height="16" class="mask"/>'
            f'<text x="{x + 18}" y="{y + 4}" class="{cls}">{text}</text>')


# --- hero: where the gates live ------------------------------------------------------------
h = zone(20, 40, 465, 350, "AS DOCUMENTED · ONE ACCOUNT, GATE IN THE CHAT")
h += zone(515, 40, 465, 350, "AS DECIDED · TWO ACCOUNTS, GATE IN IAM", accent=True)
# left column: prompt -> agent -> cli -> preview / production
h += '<line x1="150" y1="134" x2="150" y2="166" class="ln" marker-end="#AH"/>'
h += '<line x1="150" y1="234" x2="150" y2="266" class="ln" marker-end="#AH"/>'
h += node(60, 70, "Prompt", "“deploy my app”", w=180, h=64)
h += node(60, 170, "AI agent", "skill aws-amplify", w=180, h=64)
h += node(60, 270, "aws amplifygen3", "exit 252 · --yes", w=180, h=64)
h += '<line x1="240" y1="302" x2="296" y2="302" class="ln" marker-end="#AH"/>'
h += node(300, 270, "preview + production", "same credentials", w=165, h=64)
h += label(270, 202, "YES IN THE CHAT = GATE", accent=True)
# right column: agent -> sandbox ; git -> ci -> production
h += node(545, 70, "AI agent", "local + preview only", w=180, h=64)
h += '<line x1="635" y1="134" x2="635" y2="266" class="ln" marker-end="#AH"/>'
h += node(545, 270, "Sandbox account", "preview · budget alarm", cls="fo", w=180, h=64)
h += node(765, 70, "Git main", "reviewed merge", w=180, h=64)
h += '<line x1="855" y1="134" x2="855" y2="166" class="ln" marker-end="#AH"/>'
h += node(765, 170, "CI role", "deploy --env production", w=180, h=64)
h += '<line x1="855" y1="234" x2="855" y2="266" class="ln" marker-end="#AH"/>'
h += node(765, 270, "Production account", "no agent credentials", cls="fo", w=180, h=64)
h += ('<text x="20" y="420" class="s">Left: production and destroy are refused only because the agent asks first. '
      'Right: the agent’s credentials cannot reach production at all;</text>')
h += ('<text x="20" y="442" class="s">production changes only through a reviewed merge and a CI role. '
      'The tool is the same; what moves is where the gate is enforced.</text>')
svg(OUT, "where-the-gates-live", 1000, 458, "Where the gates of an agent-operated deploy live",
    "Two layouts of the same tool. On the left, as documented, a prompt goes to an AI agent with the "
    "aws-amplify skill, which runs aws amplifygen3 with one set of credentials that reach both preview "
    "and production; the only gate is the agent asking for a yes in the chat. On the right, as decided "
    "in this case, the agent only reaches a sandbox account with preview environments, and production "
    "lives in another account that only a CI role, fed by reviewed merges to the main branch, can deploy.", h)


# --- hybrid loop: local stack, cloud preview, private network -----------------------------
b = ''
for x in (200, 410, 620, 830):
    b += f'<line x1="{x}" y1="112" x2="{x + 16}" y2="112" class="ln" marker-end="#AH"/>'
b += node(20, 70, "Local stack", "Docker or Finch", w=180, h=84, sub2="Postgres · auth · API")
b += node(220, 70, "Git", "amplify.jsonc", w=190, h=84, sub2="migrations/")
b += node(430, 70, "Amplify preview", "managed Postgres", w=190, h=84, sub2="per-branch backend")
b += node(640, 70, "Network connector", "egress through a VPC", cls="fo", w=190, h=84, sub2="operator role is yours")
b += node(850, 70, "Private resource", "VPC or on-prem", w=130, h=84, sub2="via VPN")
b += label(24, 186, "LAPTOP")
b += label(224, 186, "REVIEWED")
b += label(434, 186, "AWS")
b += label(644, 186, "ALL EGRESS NEEDS NAT", accent=True)
b += ('<text x="20" y="226" class="s">The same migrations run on a laptop and in the cloud, so the hybrid part '
      'is the last hop: once a connector is attached,</text>')
b += ('<text x="20" y="246" class="s">the build, npm and even the app’s own backend URL leave through '
      'that VPC, and a subnet without a NAT route breaks all three.</text>')
svg(OUT, "hybrid-loop", 1000, 262, "The hybrid loop: local stack, cloud preview, private network",
    "Five steps from left to right: a local stack on Docker or Finch with Postgres, auth and a data API; "
    "Git holding amplify.jsonc and the migrations; an Amplify preview environment with managed Postgres "
    "and a backend per branch; a network connector that sends all outbound traffic through a VPC with an "
    "operator role the user owns; and a private resource in that VPC or on premises behind a VPN.", b)
