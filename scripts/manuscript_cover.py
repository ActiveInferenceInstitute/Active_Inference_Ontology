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

INK = "#15283A"
PAPER = "#FAF9F5"
MUTED = "#425867"
RULE = "#BBCACD"
LIST_COLORS = {"Core": "#18766F", "Entailed": "#587AA8", "Supplement": "#B37840"}
WIDTH, HEIGHT = 14.4, 10.0
PDF_WIDTH = 7.0
GRAPH_X, GRAPH_Y, RADIUS = 9.85, 5.13, 3.57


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
    ax.add_patch(Circle(
        (GRAPH_X, GRAPH_Y), RADIUS, facecolor="none",
        edgecolor=RULE, linewidth=0.48, alpha=0.7,
    ))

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
        ax.add_patch(PathPatch(curve, fill=False, edgecolor=color, linewidth=0.55, alpha=0.32))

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
            color=LIST_COLORS.get(name, MUTED), linewidth=2.7, capstyle="round",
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
        figure = Figure(figsize=(WIDTH * scale, HEIGHT * scale), facecolor=PAPER)
        ax = figure.add_axes((0, 0, 1, 1), xlim=(0, WIDTH), ylim=(0, HEIGHT), aspect="equal")
        ax.set_axis_off()
        arcs = draw_graph(ax, terms, edges, incident)

        ax.add_line(Line2D([0.65, WIDTH - 0.65], [9.43, 9.43], color=RULE, linewidth=0.8))
        ax.text(0.72, 8.67, "The release graph", color=INK, fontfamily="DejaVu Serif",
                fontsize=33, weight="bold")
        ax.text(0.75, 8.12, f"Active Inference Ontology • {release}", color=MUTED, fontsize=14)
        ax.text(0.69, 6.53, f"{len(edges):,}", color=INK, fontsize=69, weight="bold", va="baseline")
        ax.text(0.75, 5.94, "directed mentions", color=MUTED, fontsize=19, va="baseline")
        for x, value, label in ((0.75, len(terms), "Terms"), (2.85, len(incident), "Terms with edges")):
            ax.text(x, 4.83, f"{value:,}", color=INK, fontsize=30, weight="bold", va="baseline")
            ax.text(x, 4.38, label, color=MUTED, fontsize=14, va="baseline")
        ax.add_line(Line2D([0.72, 4.88], [3.71, 3.71], color=RULE, linewidth=0.65))
        ax.text(0.72, 3.19, "Curation lists", color=INK, fontsize=15, weight="bold")
        for index, (name, count, _, _) in enumerate(arcs):
            y = 2.68 - 0.48 * index
            ax.plot([0.73, 0.98], [y, y], color=LIST_COLORS.get(name, MUTED), linewidth=2.7)
            ax.text(1.12, y, name, color=INK, fontsize=14, va="center")
            ax.text(4.88, y, f"{count:,}", color=INK, fontsize=14, ha="right", va="center")

        ax.add_line(Line2D([0.65, WIDTH - 0.65], [1.08, 1.08], color=RULE, linewidth=0.8))
        ax.text(
            0.72, 0.67,
            "One dot per term. Colored arcs mark curation lists. Curves connect mention endpoints.",
            color=INK, fontsize=13,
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
        figure.savefig(output, format=fmt, dpi=120, metadata=metadata, facecolor=PAPER)
    content = output.getvalue()
    if fmt == "svg":
        # SVG path commands are whitespace-separated, including across line breaks.
        return b"\n".join(line.rstrip() for line in content.splitlines()) + b"\n"
    return content
