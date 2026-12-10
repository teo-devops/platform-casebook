"""Shared SVG primitives for platform-casebook diagrams.

Every diagram in the repository is generated from a small Python file
(docs/cases/<case>/diagrams/_src/build.py) that imports this module, so all
diagrams share one palette, one type scale and one dark-mode rule.

Rules (checked by check_structure.py):
  * colours only from PALETTE (light) and PALETTE_DARK
  * <title>, <desc>, role="img" and a viewBox; no fixed width/height
  * accent (class fo / la / at / acc) on at most two focal elements
"""
import os

PALETTE = {"paper": "#f5f5f5", "paper2": "#ececec", "card": "#ffffff", "ink": "#2d3142",
           "muted": "#4f5d75", "soft": "#8a94a8", "mono": "#5a6580", "accent": "#bf4520",
           "link": "#2e5aa8"}
PALETTE_DARK = {"paper": "#23263a", "paper2": "#2f3348", "card": "#2a2e43", "ink": "#f2f2f2",
                "muted": "#bfc0c0", "soft": "#9aa3b8", "accent": "#f08a59", "link": "#7fa8e6"}
ALLOWED_HEX = {v.lower() for v in list(PALETTE.values()) + list(PALETTE_DARK.values())} | {"#fff"}

STYLE = '''<style>
text{font-family:Geist,"Inter","Segoe UI",system-ui,sans-serif;fill:#2d3142}
.m{font-family:"Geist Mono",ui-monospace,monospace;font-size:11.5px;fill:#5a6580}
.t{font-size:13px;font-weight:600}.s{font-size:12px;fill:#4f5d75}
.lbl{font-family:"Geist Mono",ui-monospace,monospace;font-size:11px;fill:#4f5d75;letter-spacing:.02em}
.bg{fill:#f5f5f5}.box{fill:#fff;stroke:#2d3142;stroke-opacity:.55;stroke-width:1.2}
.box2{fill:#ececec;stroke:rgba(45,49,66,.14)}.fo{fill:rgba(191,69,32,.09);stroke:#bf4520;stroke-width:1.6}
.ln{stroke:#4f5d75;stroke-width:1.4;fill:none}.la{stroke:#bf4520;stroke-width:2;fill:none}
.rule{stroke:rgba(45,49,66,.16)}.mask{fill:#fff}.acc{fill:#bf4520}.at{fill:#bf4520}
.ink{fill:#2d3142}.inkl{stroke:#2d3142;stroke-width:2.4;fill:none}.mut{fill:#8a94a8}
.gone{fill:none;stroke:#8a94a8;stroke-dasharray:4 3;stroke-width:1.2}
@media (prefers-color-scheme: dark){
text{fill:#f2f2f2}.m{fill:#9aa3b8}.s,.lbl{fill:#bfc0c0}.bg{fill:#23263a}
.box{fill:#2a2e43;stroke:#f2f2f2;stroke-opacity:.5}.box2{fill:#2f3348;stroke:rgba(245,245,245,.14)}
.fo{fill:rgba(240,138,89,.12);stroke:#f08a59}.la{stroke:#f08a59}.acc,.at{fill:#f08a59}
.ln{stroke:#bfc0c0}.ink{fill:#f2f2f2}.inkl{stroke:#f2f2f2}.mut{fill:#9aa3b8}.mask{fill:#2a2e43}
.rule{stroke:rgba(245,245,245,.16)}}
</style>'''


def svg(out_dir, name, w, h, title, desc, body):
    """Write <out_dir>/<name>.svg. In body, #AH / #AA are the muted / accent arrowheads."""
    s = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-labelledby="{name}-title {name}-desc">
<title id="{name}-title">{title}</title>
<desc id="{name}-desc">{desc}</desc>
{STYLE}
<defs><marker id="{name}-ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" class="mut"/></marker>
<marker id="{name}-aa" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" class="acc"/></marker></defs>
<rect width="{w}" height="{h}" class="bg"/>
{body.replace("#AH", f"url(#{name}-ah)").replace("#AA", f"url(#{name}-aa)")}
</svg>
'''
    with open(os.path.join(out_dir, name + ".svg"), "w") as fh:
        fh.write(s)


def node(x, y, name, sub, cls="box", w=96, h=92, sub2=None):
    """A box with a name (Geist 600) and one or two mono sublabels. cls='fo' marks it focal."""
    o = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" class="{cls}"/>'
         f'<text x="{x + w / 2}" y="{y + 22}" text-anchor="middle" class="t">{name}</text>'
         f'<text x="{x + w / 2}" y="{y + 40}" text-anchor="middle" class="m">{sub}</text>')
    if sub2:
        o += f'<text x="{x + w / 2}" y="{y + 58}" text-anchor="middle" class="m">{sub2}</text>'
    return o


def label(x, y, text, accent=False, w=None):
    """Mono eyebrow label on an opaque mask (for text that sits on or near a line)."""
    w = w or int(len(text) * 7.2 + 8)
    cls = "lbl at" if accent else "lbl"
    return (f'<rect x="{x - 4}" y="{y - 13}" width="{w}" height="18" class="mask"/>'
            f'<text x="{x}" y="{y}" class="{cls}">{text}</text>')
