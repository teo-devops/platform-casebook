"""Diagrams for case 0004. Regenerate with: make diagrams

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


# --- hero: same hardware, two control models ----------------------------------------------
h = zone(20, 40, 465, 330, "SHARED SERVICES · 5 SERVERS · KUBERNETES ON BARE METAL")
h += zone(515, 40, 465, 330, "PROJECTS · 3 SERVERS · PROXMOX VE")
# left: git -> argo -> cluster, with the reconciliation loop
h += '<line x1="150" y1="134" x2="150" y2="176" class="ln" marker-end="#AH"/>'
h += '<line x1="150" y1="244" x2="150" y2="286" class="ln" marker-end="#AH"/>'
h += ('<path d="M280,322 H330 Q340,322 340,312 V222 Q340,212 330,212 H244" class="la" '
      'marker-end="#AA"/>')
h += label(352, 272, "DRIFT CORRECTED", accent=True)
h += node(60, 70, "Workload repo", "manifests · fixed tags", w=180, h=64)
h += node(60, 180, "Argo CD", "reconciles every 3 min", cls="fo", w=180, h=64)
h += node(60, 290, "Shared cluster", "kubeadm · Cilium · Longhorn", w=220, h=64)
# right: request -> MR -> terraform -> ansible -> vms
h += '<line x1="725" y1="102" x2="763" y2="102" class="ln" marker-end="#AH"/>'
h += '<line x1="860" y1="134" x2="860" y2="176" class="ln" marker-end="#AH"/>'
h += '<line x1="765" y1="212" x2="727" y2="212" class="ln" marker-end="#AH"/>'
h += '<line x1="635" y1="244" x2="635" y2="286" class="ln" marker-end="#AH"/>'
h += node(545, 70, "Request", "one YAML = one VM", w=180, h=64)
h += node(765, 70, "Merge request", "plan · second reviewer", cls="fo", w=195, h=64)
h += node(765, 180, "Terraform", "applied by CI on merge", w=195, h=64)
h += node(545, 180, "Ansible", "k3s · users · keys", w=180, h=64)
h += node(545, 290, "VMs and k3s clusters", "one pool per owner · ZFS replica", w=415, h=64)
h += ('<text x="20" y="402" class="s">Left: a controller keeps pulling the cluster back to Git. '
      'Right: a pipeline applies once per merge, and nothing watches in between.</text>')
h += ('<text x="20" y="424" class="s">The hardware is identical; what differs is who may change what, '
      'and how a change is checked.</text>')
svg(OUT, "two-control-models", 1000, 440, "Same hardware, two control models",
    "Eight identical servers split in two. Five run a shared Kubernetes cluster where Argo CD "
    "continuously reconciles each workload from its Git repository. Three run Proxmox VE, where a "
    "developer's YAML request goes through a reviewed merge request, Terraform applied by CI and "
    "Ansible, and becomes VMs or a k3s cluster in that developer's pool.", h)


# --- mechanism: the blast-radius ladder ----------------------------------------------------
b = '<line x1="40" y1="44" x2="948" y2="44" class="la" marker-end="#AA"/>'
b += label(40, 30, "BLAST RADIUS OF A MISTAKE GROWS TO THE RIGHT", accent=True)
for x in (222, 462, 702):
    b += f'<line x1="{x}" y1="112" x2="{x + 16}" y2="112" class="ln" marker-end="#AH"/>'
b += node(20, 70, "Namespace contents", "MR in the team's repo", w=202, h=84, sub2="Argo CD applies it")
b += node(240, 70, "Own VM or k3s cluster", "MR in the request repo", cls="fo", w=222, h=84,
          sub2="cluster-admin inside it")
b += node(480, 70, "Shared cluster scope", "CRDs · ingress · versions", w=222, h=84, sub2="admin only, by hand")
b += node(720, 70, "Hypervisor and network", "RBAC · pools · storage", w=230, h=84,
          sub2="admin only, scripted")
b += label(24, 186, "DEVELOPER, ALONE")
b += label(244, 186, "DEVELOPER + ONE REVIEWER", accent=True)
b += label(484, 186, "PLATFORM ADMIN")
b += label(724, 186, "PLATFORM ADMIN")
b += ('<text x="20" y="226" class="s">Autonomy is cheap where a mistake stays inside one team. '
      'The second box is what the Proxmox side adds:</text>')
b += ('<text x="20" y="246" class="s">a whole cluster a developer can break, '
      'with a newer Kubernetes than the shared one, without touching anyone else.</text>')
svg(OUT, "blast-radius-ladder", 970, 262, "Who may change what, ordered by blast radius",
    "Four levels of change from left to right, each with a larger blast radius: the contents of a "
    "namespace, changed by a developer through a merge request and applied by Argo CD; a developer's "
    "own VM or k3s cluster, requested by merge request with one reviewer; the scope of the shared "
    "cluster, changed only by the platform admin; and the hypervisor and network, changed only by "
    "the platform admin with scripts.", b)


# --- situation: capacity before and after moving two servers -------------------------------
def bar(x, y, units, cls, text, sub):
    w = units * 52
    return (f'<rect x="{x}" y="{y}" width="{w}" height="40" rx="5" class="{cls}"/>'
            f'<text x="{x + 14}" y="{y + 25}" class="t">{text}</text>'
            f'<text x="{x + w + 14}" y="{y + 25}" class="m">{sub}</text>')


c = zone(20, 40, 960, 140, "TODAY (MEASURED)")
c += zone(20, 214, 960, 140, "PLANNED: TWO WORKERS MOVE FROM KUBERNETES TO PROXMOX", accent=True)
c += bar(44, 66, 5, "box", "Kubernetes · 5", "310 GiB RAM · 52 % in use · 377 pods")
c += bar(44, 118, 3, "box", "Proxmox · 3", "186 GiB RAM · ~130 GiB assignable · one host at 54 of 62 GiB")
c += bar(44, 240, 3, "box", "Kubernetes · 3", "186 GiB RAM · ~89 % before load is reduced")
c += bar(44, 292, 5, "fo", "Proxmox · 5", "310 GiB RAM · ~215 GiB assignable · quorum tolerates 2 failures")
c += ('<text x="20" y="384" class="s">Memory, not CPU, is the limit on both sides: every server has '
      '32 threads and 62 GiB.</text>')
svg(OUT, "capacity-rebalance", 1000, 400, "Capacity before and after moving two servers",
    "Today five servers run the shared Kubernetes cluster and three run Proxmox VE, where about 130 "
    "GiB of memory can be assigned and one host is almost full. The plan moves two Kubernetes workers "
    "to Proxmox: Kubernetes drops to three servers at about 89 percent memory before load is reduced, "
    "and Proxmox grows to five, with about 215 GiB assignable and a quorum that tolerates two "
    "failures.", c)
