"""Draw the manuscript cover from the released terms and their lexical mentions."""

from __future__ import annotations

import io
import math
from collections import Counter
from typing import Any

import matplotlib as mpl
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Arc, Circle, PathPatch
from matplotlib.path import Path

INK = "#112337"
PAPER = "#F6EFE1"
MUTED = "#B9CDDA"
RULE = "#577487"
LIST_COLORS = {"Core": "#79D9C8", "Entailed": "#93B5EB", "Supplement": "#EAB477"}
WIDTH, HEIGHT = 14.4, 10.0
PDF_WIDTH = 7.0
GRAPH_X, GRAPH_Y, RADIUS = 9.85, 5.13, 3.44


def radial_layout(terms: list[dict[str, Any]]) -> tuple[
    dict[str, tuple[float, float]], list[tuple[str, int, float, float]]
]:
    """Allocate equal angular slots to terms, grouped by list and ordered by label."""
    counts = Counter(term["list"] for term in terms)
    order = [name for name in LIST_COLORS if name in counts]
    order.extend(sorted(counts.keys() - LIST_COLORS.keys()))
    step = math.tau / max(len(terms), 1)
    slots: dict[str, tuple[float, float]] = {}
    arcs = []
    offset = 0
    for name in order:
        group = sorted(
            (term for term in terms if term["list"] == name),
            key=lambda term: (term["term"].casefold(), term["id"]),
        )
        start = math.pi / 2 - offset * step
        end = start - len(group) * step
        arcs.append((name, len(group), start, end))
        for index, term in enumerate(group):
            angle = start - (index + 0.5) * step
            slots[term["id"]] = (math.cos(angle), math.sin(angle))
        offset += len(group)
    return slots, arcs


def graph_point(unit: tuple[float, float], scale: float = 1) -> tuple[float, float]:
    return GRAPH_X + RADIUS * scale * unit[0], GRAPH_Y + RADIUS * scale * unit[1]


def draw_graph(
    ax: Axes,
    terms: list[dict[str, Any]],
    edges: list[tuple[str, str]],
    incident: Counter[str],
) -> list[tuple[str, int, float, float]]:
    slots, arcs = radial_layout(terms)
    layout = {term["id"]: term["list"] for term in terms}
    for fraction in (0.38, 0.68, 1.0):
        ring = Circle(
            (GRAPH_X, GRAPH_Y), RADIUS * fraction, facecolor="none",
            edgecolor=RULE, linewidth=0.5, alpha=0.45,
        )
        ax.add_patch(ring)

    for source_id, target_id in edges:
        start = slots[source_id]
        end = slots[target_id]
        # Opposite directions arc to different sides, keeping reciprocal pairs visible.
        first_control = (0.28 * start[0] - 0.13 * start[1], 0.28 * start[1] + 0.13 * start[0])
        last_control = (0.28 * end[0] + 0.13 * end[1], 0.28 * end[1] - 0.13 * end[0])
        curve = Path(
            [graph_point(point) for point in (start, first_control, last_control, end)],
            [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4],
        )
        color = LIST_COLORS.get(layout[source_id], MUTED)
        ax.add_patch(PathPatch(curve, fill=False, edgecolor=color, linewidth=0.53, alpha=0.32))

    for term in terms:
        term_id = term["id"]
        point = graph_point(slots[term_id])
        connected = incident[term_id] > 0
        color = LIST_COLORS.get(term["list"], MUTED)
        ax.plot(*point, marker="o", color=color, markersize=2.8 if connected else 1.9,
                markeredgewidth=0, alpha=0.97 if connected else 0.57)

    rail_size = 2 * (RADIUS + 0.25)
    for name, _, start, end in arcs:
        gap = min(0.024, (start - end) / 4)
        rail = Arc(
            (GRAPH_X, GRAPH_Y), rail_size, rail_size,
            theta1=math.degrees(end + gap), theta2=math.degrees(start - gap),
            color=LIST_COLORS.get(name, MUTED), linewidth=3.2, capstyle="round",
        )
        ax.add_patch(rail)
    return arcs


def cover_bytes(source: dict[str, Any], fmt: str) -> bytes:
    """Export the same source-derived cover as editable SVG, vector PDF, or PNG."""
    terms = source["terms"]
    edges = [
        (term["id"], relation["target"])
        for term in terms
        for relation in term["relations"]
        if relation["type"] == "mentions"
    ]
    incident = Counter(endpoint for edge in edges for endpoint in edge)
    release = source["release"]["version"]
    description = "One dot per term, grouped by curation list, with a curve for each stored mention."
    metadata = {
        "svg": {"Title": f"Vocabulary and mention graph, {release}", "Description": description, "Date": None},
        "pdf": {"Title": f"Vocabulary and mention graph, {release}", "Subject": description,
                "CreationDate": None, "ModDate": None},
        "png": {"Title": f"Vocabulary and mention graph, {release}", "Description": description},
    }[fmt]
    with mpl.rc_context():
        mpl.rcdefaults()
        mpl.rcParams.update({
            "font.family": "DejaVu Sans",
            "path.simplify": False,
            "pdf.fonttype": 42,
            "svg.fonttype": "none",
            "svg.hashsalt": "active-inference-ontology-cover",
        })
        # Keep the PDF form at page scale for downstream tools that inspect its coordinates.
        scale = PDF_WIDTH / WIDTH if fmt == "pdf" else 1
        figure = Figure(figsize=(WIDTH * scale, HEIGHT * scale), facecolor=INK)
        ax = figure.add_axes((0, 0, 1, 1), xlim=(0, WIDTH), ylim=(0, HEIGHT), aspect="equal")
        ax.set_axis_off()
        arcs = draw_graph(ax, terms, edges, incident)

        ax.add_line(Line2D([0.65, WIDTH - 0.65], [9.43, 9.43], color=RULE, linewidth=0.8))
        ax.add_line(Line2D([5.48, 5.48], [1.18, 9.04], color=RULE, linewidth=0.65))
        ax.text(0.72, 8.82, "VOCABULARY & GRAPH", color=MUTED, fontsize=15, weight="bold")
        ax.text(WIDTH - 0.7, 8.95, f"RELEASE {release.upper()}", color=MUTED,
                fontsize=12, weight="bold", ha="right")

        metrics = (
            (len(terms), "canonical terms"),
            (len(edges), "directed mentions"),
            (len(incident), "terms with a mention edge"),
        )
        for index, (value, label) in enumerate(metrics):
            y = 7.53 - 1.89 * index
            ax.text(0.69, y, f"{value:,}", color=PAPER, fontsize=52, weight="bold", va="baseline")
            ax.text(0.74, y - 0.49, label, color=MUTED, fontsize=16, va="baseline")
        ax.add_line(Line2D([0.72, 4.88], [3.14, 3.14], color=RULE, linewidth=0.65))
        ax.text(0.72, 2.69, "CURATION LISTS", color=MUTED, fontsize=12, weight="bold")
        for index, (name, count, _, _) in enumerate(arcs):
            y = 2.25 - 0.42 * index
            ax.plot([0.73, 0.97], [y, y], color=LIST_COLORS.get(name, MUTED), linewidth=3.0)
            ax.text(1.12, y, name, color=PAPER, fontsize=14, va="center")
            ax.text(4.88, y, f"{count:,}", color=PAPER, fontsize=14, ha="right", va="center")

        ax.add_line(Line2D([0.65, WIDTH - 0.65], [1.08, 1.08], color=RULE, linewidth=0.8))
        ax.text(
            0.72, 0.67,
            "One dot per term. Colored arcs mark curation lists. Curves connect mention endpoints.",
            color=PAPER, fontsize=13,
        )
        ax.text(
            0.72, 0.36,
            "Larger dots have a mention edge. The focal network shows its edge directions.",
            color=MUTED, fontsize=11,
        )

        for label in ax.texts:
            label.set_fontsize(label.get_fontsize() * scale)
        for line in ax.lines:
            line.set_linewidth(line.get_linewidth() * scale)
            line.set_markersize(line.get_markersize() * scale)
            line.set_markeredgewidth(line.get_markeredgewidth() * scale)
        for patch in ax.patches:
            patch.set_linewidth(patch.get_linewidth() * scale)

        output = io.BytesIO()
        figure.savefig(output, format=fmt, dpi=120, metadata=metadata, facecolor=INK)
    content = output.getvalue()
    if fmt == "svg":
        # SVG path commands are whitespace-separated, including across line breaks.
        return b"\n".join(line.rstrip() for line in content.splitlines()) + b"\n"
    return content
