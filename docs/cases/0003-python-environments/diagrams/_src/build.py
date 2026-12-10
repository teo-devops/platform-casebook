"""Diagrams for case 0003. Regenerate with: make diagrams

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


# --- hero: three layers, each with one owner ------------------------------------------
h = zone(20, 30, 960, 96, "1 · SYSTEM PYTHON: OWNED BY THE OPERATING SYSTEM, NEVER INSTALL INTO IT")
h += zone(20, 156, 960, 112, "2 · TOOLS: INSTALLED ONCE, EACH IN ITS OWN ISOLATED ENVIRONMENT")
h += zone(20, 298, 960, 112, "3 · ONE .venv PER PROJECT")
h += node(330, 52, "/usr/bin/python3", "3.12 · externally managed (PEP 668)", w=340, h=58)
h += '<path d="M150,250 V271 Q150,279 158,279 H362 Q370,279 370,287 V312" class="ln" marker-end="#AH"/>'
h += '<path d="M150,250 V271 Q150,279 158,279 H612 Q620,279 620,287 V312" class="ln" marker-end="#AA"/>'
h += '<path d="M150,250 V271 Q150,279 158,279 H862 Q870,279 870,287 V312" class="ln" marker-end="#AH"/>'
h += label(186, 284, "KERNELS (ipykernel)")
h += node(50, 178, "JupyterLab", "uv tool install jupyterlab", w=200, h=72)
h += node(400, 178, "Internal CLI", "uv tool install --editable", w=200, h=72)
h += node(750, 178, "ansible", "pipx install", w=200, h=72)
h += node(270, 314, "analysis/.venv", "pandas · ipykernel", w=200, h=72)
h += node(520, 314, "features/.venv", "polars · pyspark", cls="fo", w=200, h=72)
h += node(770, 314, "model/.venv", "scikit-learn · mlflow", w=200, h=72)
h += ('<text x="20" y="440" class="s">Each layer has one owner: the OS updates layer 1, the tool manager layer 2, '
      'and each project its own .venv in layer 3.</text>')
svg(OUT, "environment-layers", 1000, 456, "Three layers of Python on one data workstation",
    "The system interpreter belongs to the operating system and receives no packages; tools such as JupyterLab "
    "and command-line programs are installed once in isolated environments; each data project has its own "
    ".venv, which the single Jupyter server uses as a kernel.", h)


# --- situation: why the server would not start, and the fix ----------------------------
s = zone(20, 30, 960, 132, "BEFORE: ONE IDE WINDOW FOR A FOLDER OF 14 PROJECTS", accent=True)
s += zone(20, 196, 960, 132, "AFTER: ONE IDE WINDOW PER PROJECT")
for y in (96, 262):
    s += f'<line x1="220" y1="{y}" x2="258" y2="{y}" class="ln" marker-end="#AH"/>'
    s += f'<line x1="460" y1="{y}" x2="498" y2="{y}" class="ln" marker-end="#AH"/>'
    s += f'<line x1="720" y1="{y}" x2="758" y2="{y}" class="ln" marker-end="#AH"/>'
s += node(40, 60, "IDE project", "the whole course folder", w=180, h=72)
s += node(260, 60, "Interpreter", "/usr/bin/python3", cls="fo", w=200, h=72)
s += node(500, 60, "pip install jupyter", "refused (PEP 668)", w=220, h=72)
s += node(760, 60, "Jupyter server", "never starts", w=200, h=72)
s += node(40, 226, "IDE project", "one repository", w=180, h=72)
s += node(260, 226, "Interpreter", "&lt;project&gt;/.venv", w=200, h=72)
s += node(500, 226, "uv sync", "pandas · ipykernel · lock", w=220, h=72)
s += node(760, 226, "Jupyter server", "starts on first cell", cls="fo", w=200, h=72)
s += ('<text x="20" y="356" class="s">The notebook was never the problem: the IDE starts Jupyter with the '
      'interpreter of the project that contains it.</text>')
svg(OUT, "before-after", 1000, 372, "Why the notebook server would not start",
    "Before, the IDE opened a folder of 14 projects as one project whose interpreter was the system Python, "
    "so Jupyter could not be installed and the server never started; after, each repository is its own IDE "
    "project with its own .venv, and the server starts on the first cell.", s)


# --- mechanism: one server, many kernels -------------------------------------------------
m = '<line x1="200" y1="120" x2="278" y2="120" class="ln" marker-end="#AH"/>'
m += '<path d="M480,104 H540 Q550,104 550,94 V72 Q550,62 560,62 H598" class="ln" marker-end="#AH"/>'
m += '<path d="M480,136 H540 Q550,136 550,146 V168 Q550,178 560,178 H598" class="ln" marker-end="#AA"/>'
m += label(300, 52, "ONE PER MACHINE")
m += label(612, 238, "ONE PER PROJECT")
m += node(20, 84, "IDE or browser", "edits .ipynb", w=180, h=72)
m += node(280, 84, "Jupyter server", "files, sessions, UI", w=200, h=72)
m += node(600, 26, "Kernel: project A", "A/.venv/bin/python", w=220, h=72)
m += node(600, 142, "Kernel: project B", "B/.venv/bin/python", cls="fo", w=220, h=72)
m += ('<text x="20" y="276" class="s">The server opens and saves notebooks; the kernel runs the cells. '
      'Packages must be in the kernel, not in the server.</text>')
svg(OUT, "server-and-kernels", 840, 292, "One Jupyter server, one kernel per project",
    "An IDE or a browser talks to a single Jupyter server, which starts a kernel per notebook; each kernel is "
    "the Python of one project's .venv, so the cells see that project's packages.", m)


# --- the lockfile travels: laptop to pipeline, training and serving -----------------------
p = zone(20, 40, 220, 250, "DEVELOPMENT")
p += zone(270, 40, 220, 250, "CI · DEVOPS")
p += zone(520, 40, 460, 250, "PRODUCTION · DATAOPS AND MLOPS")
p += '<line x1="130" y1="124" x2="130" y2="164" class="ln" marker-end="#AH"/>'
p += '<line x1="220" y1="196" x2="290" y2="196" class="ln" marker-end="#AA"/>'
p += '<line x1="380" y1="124" x2="380" y2="164" class="ln" marker-end="#AH"/>'
p += '<path d="M470,196 H500 Q510,196 510,186 V100 Q510,90 520,90 H538" class="ln" marker-end="#AH"/>'
p += '<line x1="470" y1="196" x2="538" y2="196" class="ln" marker-end="#AH"/>'
p += '<path d="M470,196 H500 Q510,196 510,206 V250 Q510,260 520,260 H538" class="ln" marker-end="#AH"/>'
p += node(40, 60, "pyproject + lock", "uv.lock in Git", cls="fo", w=180, h=64)
p += node(40, 166, "Local .venv", "notebook kernel · tests", w=180, h=64)
p += node(290, 60, "CI job", "uv sync --frozen", w=180, h=64)
p += node(290, 166, "Container image", "same lock, frozen", w=180, h=64)
p += node(540, 62, "Pipeline task", "Airflow / Dagster · Spark", w=420, h=56)
p += node(540, 168, "Training run", "MLflow logs the lock and data version", w=420, h=56)
p += node(540, 234, "Model serving", "same image, pinned model", w=420, h=48)
p += ('<text x="20" y="318" class="s">One lockfile, four places: if a package version differs between the notebook '
      'and production, the result is no longer the one you tested.</text>')
svg(OUT, "lockfile-to-production", 1000, 334, "The same lockfile from the notebook to production",
    "The project's pyproject.toml and lockfile build the local .venv used by notebooks and tests, the CI job, "
    "and a container image; that image runs pipeline tasks, training runs that record the lock, and model "
    "serving.", p)
