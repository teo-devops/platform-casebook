"""Diagrams for case 0001. Regenerate with: make diagrams"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "skills", "casebook-post", "scripts"))
from svgkit import node, svg  # noqa: E402

OUT = os.path.dirname(HERE)


def st(x,label,top,lines,focal=False,r=14):
    c='fo' if focal else 'box'
    o=f'<circle cx="{x}" cy="104" r="{r}" class="{c}"/><text x="{x}" y="108" text-anchor="middle" class="t{" at" if focal else ""}">{label}</text><text x="{x}" y="64" text-anchor="middle" class="t">{top}</text>'
    for i,l in enumerate(lines):
        cls='s at' if l.startswith('!') else ('s' if l.startswith('~') else 'm')
        o+=f'<text x="{x}" y="{150+18*i}" text-anchor="middle" class="{cls}">{l.lstrip("!~")}</text>'
    return o
svg(OUT,'route',1100,250,'Migration route in five maintenance windows','From today to the new data path: two nodes leave, three storage upgrades and three control-plane upgrades follow; only the first window drains nodes.',
 '<line x1="90" y1="104" x2="1010" y2="104" class="ln" marker-end="#AH"/>'
 +'<circle cx="90" cy="104" r="12" class="box"/><text x="90" y="64" text-anchor="middle" class="t">TODAY</text><text x="90" y="150" text-anchor="middle" class="m">5 nodes · k8s 1.30</text><text x="90" y="168" text-anchor="middle" class="m">storage ×3 replicas</text>'
 +st(290,'M','Scale-in',['2 drains, data evacuated first','3 nodes · 2 replicas','~platform team + network'],True,16)
 +st(490,'L','Storage ×3',['1.6 → 1.7 → 1.8','in place, 0 drains'])
 +st(690,'K','Control plane ×3',['apiserver 1.31 → 1.33','kubelets stay on 1.30','!--skip-phases kube-proxy'])
 +st(890,'P','New data path',['Gateway API CRDs v1.6','new gateway controller','~release tag'])
 +'<text x="1040" y="108" class="s">Next phase</text><text x="1040" y="126" class="m">later</text>'
 +'<rect x="190" y="214" width="200" height="22" rx="3" class="fo"/><text x="290" y="229" text-anchor="middle" class="lbl at">ONLY WINDOW WITH DRAINS</text>')

b='<text x="20" y="28" class="lbl">BEFORE · 5 NODES · 3 REPLICAS</text>'
b+=node(20,40,'cp-1','etcd only','box',sub2='no data')
for i,x in enumerate([126,232,338,444]): b+=node(x,40,f'worker-{i+1}','worker')
b+='<circle cx="160" cy="112" r="7" class="ink"/><circle cx="266" cy="112" r="7" class="ink"/><circle cx="372" cy="112" r="7" class="ink"/><circle cx="188" cy="112" r="7" class="mut"/><circle cx="400" cy="112" r="7" class="mut"/><circle cx="506" cy="112" r="7" class="mut"/>'
b+='<circle cx="27" cy="156" r="6" class="ink"/><text x="38" y="160" class="s">volume A</text><circle cx="114" cy="156" r="6" class="mut"/><text x="125" y="160" class="s">volume B · 310 GiB RAM · 54 % used</text>'
b+='<line x1="280" y1="178" x2="280" y2="218" class="la" marker-end="#AA"/><rect x="296" y="188" width="236" height="20" class="mask"/><text x="300" y="202" class="lbl at">2 NODES MOVE TO VIRTUALIZATION</text>'
b+='<text x="20" y="250" class="lbl">AFTER · 3 NODES · 2 REPLICAS</text>'
b+=node(20,262,'cp-1','etcd only','box',sub2='no data')+node(126,262,'worker-1','copy 1','fo')+node(232,262,'worker-2','copy 2','fo')
b+='<rect x="338" y="262" width="96" height="92" rx="6" class="gone"/><text x="386" y="304" text-anchor="middle" class="s">worker-3 → VMs</text><rect x="444" y="262" width="96" height="92" rx="6" class="gone"/><text x="492" y="304" text-anchor="middle" class="s">worker-4 → VMs</text>'
b+='<circle cx="160" cy="334" r="7" class="ink"/><circle cx="188" cy="334" r="7" class="mut"/><circle cx="266" cy="334" r="7" class="ink"/><circle cx="294" cy="334" r="7" class="mut"/>'
b+='<text x="20" y="382" class="s">186 GiB RAM · ~89 % used · no N-1 tolerance</text><text x="20" y="402" class="s">one storage node down = every volume on a single copy</text>'
svg(OUT,'topology',560,420,'Cluster before and after the scale-in','Five nodes with three storage replicas become three nodes where only two hold storage, so each volume keeps two replicas.',b)

e='<text x="20" y="26" class="lbl">A · DRAIN FIRST</text>'
e+='<rect x="20" y="40" width="150" height="62" rx="6" class="box"/><text x="95" y="60" text-anchor="middle" class="t">t0 · normal</text><circle cx="70" cy="84" r="8" class="ink"/><circle cx="120" cy="84" r="8" class="ink"/>'
e+='<rect x="190" y="40" width="150" height="62" rx="6" class="fo"/><text x="265" y="60" text-anchor="middle" class="t">t1 · drain</text><circle cx="240" cy="84" r="8" class="ink"/><circle cx="290" cy="84" r="8" class="gone"/>'
e+='<rect x="360" y="40" width="160" height="62" rx="6" class="box"/><text x="440" y="60" text-anchor="middle" class="t">t2 · rebuild</text><circle cx="410" cy="84" r="8" class="ink"/><circle cx="460" cy="84" r="8" class="ink"/>'
e+='<text x="190" y="122" class="s at">between t1 and t2: a single copy</text><text x="20" y="176" class="lbl">B · EVACUATE FIRST</text>'
e+='<rect x="20" y="190" width="150" height="62" rx="6" class="box"/><text x="95" y="210" text-anchor="middle" class="t">t0 · normal</text><circle cx="70" cy="234" r="8" class="ink"/><circle cx="120" cy="234" r="8" class="ink"/>'
e+='<rect x="190" y="190" width="150" height="62" rx="6" class="box"/><text x="265" y="210" text-anchor="middle" class="t">t1 · eviction</text><circle cx="230" cy="234" r="8" class="ink"/><circle cx="265" cy="234" r="8" class="ink"/><circle cx="300" cy="234" r="8" class="mut"/>'
e+='<rect x="360" y="190" width="160" height="62" rx="6" class="box"/><text x="440" y="210" text-anchor="middle" class="t">t2 · drain</text><circle cx="410" cy="234" r="8" class="ink"/><circle cx="460" cy="234" r="8" class="ink"/>'
e+='<text x="190" y="272" class="s">the new copy exists before the old one goes</text><line x1="20" y1="300" x2="520" y2="300" class="rule"/>'
e+='<circle cx="32" cy="328" r="7" class="ink"/><text x="46" y="332" class="s">healthy replica</text><circle cx="152" cy="328" r="7" class="mut"/><text x="166" y="332" class="s">replica being rebuilt or retired</text><circle cx="32" cy="358" r="7" class="gone"/><text x="46" y="362" class="s">unreachable replica (node drained)</text>'
svg(OUT,'evict-vs-drain',540,390,'Drain first versus evacuate first','Draining first leaves a volume with one reachable copy until it rebuilds; evacuating replicas first keeps two copies the whole time.',e)

k='<text x="20" y="26" class="lbl">MINOR VERSION</text>'
for v,y in [('1.30',340),('1.31',270),('1.32',200),('1.33',130),('1.34',60)]:
    k+=f'<text x="40" y="{y+4}" text-anchor="end" class="m">{v}</text><line x1="50" y1="{y}" x2="520" y2="{y}" class="rule"/>'
k+='<polyline points="80,340 180,340 180,270 280,270 280,200 380,200 380,130 470,130" class="la"/><polyline points="80,340 470,340" class="inkl"/>'
k+='<text x="120" y="360" class="m">today</text><text x="210" y="360" class="m">K1</text><text x="310" y="360" class="m">K2</text><text x="410" y="360" class="m">K3</text>'
k+='<rect x="392" y="104" width="76" height="18" class="mask"/><text x="396" y="117" class="lbl at">APISERVER</text><rect x="392" y="314" width="70" height="18" class="mask"/><text x="396" y="327" class="lbl">KUBELETS</text>'
k+='<line x1="486" y1="136" x2="486" y2="334" stroke="#8a94a8" stroke-dasharray="4 3"/><text x="494" y="240" class="t">3</text><line x1="470" y1="60" x2="520" y2="60" class="la" stroke-dasharray="5 4"/>'
k+='<text x="260" y="52" class="s">1.34 with kubelets on 1.30 = 4: not allowed</text><text x="20" y="400" class="s">Next phase: kubelets first, then the control plane</text>'
svg(OUT,'version-skew',540,420,'API server versus kubelet skew','The API server steps from 1.30 to 1.33 while kubelets stay on 1.30; the skew reaches three, the maximum allowed, so the next upgrade must move kubelets first.',k)

p='<line x1="150" y1="92" x2="196" y2="92" class="ln" marker-end="#AH"/><line x1="356" y1="92" x2="402" y2="92" class="ln" marker-end="#AH"/><line x1="562" y1="92" x2="608" y2="92" class="ln" marker-end="#AH"/><line x1="768" y1="92" x2="814" y2="92" class="ln" marker-end="#AH"/>'
p+=node(20,56,'preflight','images, checks',w=130,h=72)+node(196,56,'static pods','etcd, apiserver…',w=160,h=72)+node(402,56,'kubelet config','ConfigMap + file',w=160,h=72)+node(608,56,'addon CoreDNS','Deployment',w=160,h=72)+node(814,56,'addon kube-proxy','SKIP on 1.32 and 1.33','fo',w=166,h=72)
p+='<text x="276" y="160" text-anchor="middle" class="s">API down for minutes</text><text x="482" y="160" text-anchor="middle" class="s">a 1.30 kubelet still reads it</text><text x="897" y="160" text-anchor="middle" class="s at">else it clashes with Cilium</text>'
p+='<text x="20" y="206" class="s">kubeadm keeps its own rollback copies in /etc/kubernetes/tmp/kubeadm-backup-manifests-* and kubeadm-backup-etcd-*</text>'
svg(OUT,'kubeadm-phases',1000,230,'What kubeadm upgrade apply touches','kubeadm upgrades the static control-plane pods, rewrites the kubelet configuration and re-applies addons; from 1.32 on, the kube-proxy addon must be skipped on clusters without kube-proxy.',p)

a='<text x="20" y="30" class="lbl at">A · THIS CASE, AFTER THE SCALE-IN</text><rect x="20" y="44" width="320" height="250" rx="8" class="box2"/>'
a+='<rect x="40" y="64" width="280" height="54" rx="6" class="fo"/><text x="56" y="88" class="t">1 control-plane node</text><text x="56" y="106" class="m">etcd + apiserver, no redundancy</text>'
a+='<rect x="40" y="134" width="132" height="90" rx="6" class="box"/><text x="56" y="158" class="t">worker</text><text x="56" y="176" class="m">pods + disk</text><circle cx="150" cy="204" r="7" class="ink"/>'
a+='<rect x="188" y="134" width="132" height="90" rx="6" class="box"/><text x="204" y="158" class="t">worker</text><text x="204" y="176" class="m">pods + disk</text><circle cx="298" cy="204" r="7" class="ink"/>'
a+='<text x="40" y="250" class="s">Cheap. The control plane is a single</text><text x="40" y="268" class="s">point of failure; each worker holds 1 of 2 copies.</text>'
a+='<text x="370" y="30" class="lbl">B · HIGHLY AVAILABLE CONTROL PLANE</text><rect x="370" y="44" width="320" height="250" rx="8" class="box2"/>'
for i,x in enumerate([390,488,586]):
    a+=f'<rect x="{x}" y="64" width="84" height="54" rx="6" class="box"/><text x="{x+10}" y="88" class="t">CP {i+1}</text><text x="{x+10}" y="106" class="m">etcd</text>'
    a+=f'<rect x="{x}" y="134" width="84" height="90" rx="6" class="box"/><text x="{x+10}" y="158" class="t">worker</text><circle cx="{x+62}" cy="204" r="7" class="ink"/>'
a+='<text x="390" y="250" class="s">etcd quorum 2 of 3: upgrade one control</text><text x="390" y="268" class="s">plane at a time with no API outage. 3 replicas.</text>'
a+='<text x="720" y="30" class="lbl">C · EXTERNAL STORAGE</text><rect x="720" y="44" width="320" height="250" rx="8" class="box2"/>'
a+='<rect x="740" y="64" width="280" height="54" rx="6" class="box"/><text x="756" y="88" class="t">control plane</text><text x="756" y="106" class="m">1 or 3 nodes</text>'
a+='<rect x="740" y="134" width="132" height="58" rx="6" class="box"/><text x="756" y="166" class="t">stateless worker</text><rect x="888" y="134" width="132" height="58" rx="6" class="box"/><text x="904" y="166" class="t">stateless worker</text>'
a+='<rect x="740" y="206" width="280" height="40" rx="6" class="fo"/><text x="756" y="231" class="t">Ceph / SAN / NFS outside the cluster</text>'
a+='<text x="740" y="270" class="s">Drains do not touch data; storage is</text><text x="740" y="288" class="s">maintained with its own protocol.</text>'
a+='<circle cx="32" cy="330" r="7" class="ink"/><text x="46" y="334" class="s">copy of a volume</text><rect x="200" y="322" width="16" height="16" rx="3" class="fo"/><text x="224" y="334" class="s">what constrains maintenance the most</text>'
svg(OUT,'architectures',1060,360,'Three control-plane and storage topologies','A single control plane with storage on the workers, a highly available control plane with hyperconverged storage, and storage kept outside the cluster.',a)

q='<line x1="70" y1="360" x2="500" y2="360" class="ln"/><line x1="70" y1="360" x2="70" y2="30" class="ln"/>'
q+='<text x="285" y="396" text-anchor="middle" class="s">extra hardware needed →</text><text x="22" y="200" class="s" transform="rotate(-90 22 200)" text-anchor="middle">data exposure →</text>'
q+='<circle cx="110" cy="90" r="9" class="mut"/><text x="126" y="86" class="t">Full in-place</text><text x="126" y="104" class="m">drain every node × step</text>'
q+='<circle cx="110" cy="320" r="11" class="fo"/><text x="128" y="316" class="t at">Control plane only</text><text x="128" y="334" class="m">this case · pays in skew</text>'
q+='<circle cx="270" cy="200" r="9" class="mut"/><text x="286" y="196" class="t">Surge</text><text x="286" y="214" class="m">add 1 new, remove 1 old</text>'
q+='<circle cx="370" cy="270" r="9" class="mut"/><text x="300" y="294" class="t">Blue/green node pool</text>'
q+='<circle cx="460" cy="320" r="9" class="mut"/><text x="380" y="350" class="t">Blue/green cluster</text>'
svg(OUT,'strategies',520,420,'Upgrade strategies by extra hardware and data exposure','Strategies that need more spare hardware expose data less; the control-plane-only approach needs neither, but accumulates version skew.',q)

w='<rect x="20" y="40" width="300" height="60" rx="6" class="fo"/><text x="36" y="66" class="t">1 · BestEffort</text><text x="36" y="86" class="m">no requests, no limits</text>'
w+='<rect x="20" y="116" width="300" height="60" rx="6" class="box"/><text x="36" y="142" class="t">2 · Burstable</text><text x="36" y="162" class="m">usage above requests</text>'
w+='<rect x="20" y="192" width="300" height="60" rx="6" class="box2"/><text x="36" y="218" class="t">3 · Guaranteed</text><text x="36" y="238" class="m">requests = limits</text>'
w+='<line x1="360" y1="56" x2="360" y2="236" class="la" marker-end="#AA"/><text x="376" y="70" class="s">evicted first</text><text x="376" y="240" class="s">evicted last</text>'
w+='<text x="20" y="282" class="s">in this case: hundreds of pods without limits, almost all in row 1</text>'
svg(OUT,'qos-eviction',540,300,'Eviction order under memory pressure','When a node runs out of memory the kubelet evicts BestEffort pods first, then Burstable pods above their requests, and Guaranteed pods last.',w)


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
