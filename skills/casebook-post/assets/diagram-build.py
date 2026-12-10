"""Diagrams for case {{NUM}}. Regenerate with: make diagrams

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

# Example: replace with the real diagrams of the case.
body = node(20, 40, "before", "TODO") + '<line x1="116" y1="86" x2="196" y2="86" class="ln" marker-end="#AH"/>'
body += node(200, 40, "after", "TODO", cls="fo")
svg(OUT, "TODO-hero", 340, 160, "TODO: diagram title", "TODO: one sentence describing the diagram.", body)
