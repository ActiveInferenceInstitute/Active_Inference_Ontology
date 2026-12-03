"""Render source-derived figures for the Active Inference Ontology manuscript."""

from __future__ import annotations

import io
from collections import Counter
from collections.abc import Iterable
from textwrap import fill
from typing import Any

IVORY = "#F7F4EB"
NAVY = "#12283D"
TEAL = "#117C75"
AMBER = "#C87A35"
MUTED = "#4C6070"
RULE = "#B9C6C6"
PALE_TEAL = "#E2EEEA"
PALE_AMBER = "#F3E6D6"
LIGHT = "#DADFD8"
GRAPH_SEED = "term-active-inference"
LISTS = ("Core", "Entailed", "Supplement")
FIELDS = (
    ("Tag", "tag"),
    ("Primary definition", "primaryDefinition"),
    ("Correct example", "correctExample"),
    ("Incorrect example", "incorrectExample"),
    ("Connection text", "connectionsText"),
)
FIGURE_RC: dict[str, Any] = {
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "figure.dpi": 160,
    "savefig.dpi": 160,
    "figure.facecolor": IVORY,
    "savefig.facecolor": IVORY,
    "axes.facecolor": IVORY,
    "text.color": NAVY,
    "text.hinting": "default",
}
PLATES = {
    "vocabulary_portrait": "term_composition",
    "term_network": "relation_structure",
    "reading_guide": "metadata_completeness",
}


def title(fig: Any, heading: str, deck: str) -> None:
    fig.text(.06, .91, heading, fontfamily="DejaVu Serif", fontsize=21, weight="bold", va="top")
    fig.text(.06, .81, deck, color=MUTED, fontsize=10, va="top")


def footer(fig: Any, note: str) -> None:
    fig.text(.06, .06, note, color=MUTED, fontsize=9, va="bottom", linespacing=1.45)


def diagram(fig: Any, bounds: tuple[float, float, float, float]) -> Any:
    ax = fig.add_axes(bounds, xlim=(0, 1), ylim=(0, 1))
    ax.set_axis_off()
    return ax


def box(ax: Any, x: float, y: float, w: float, h: float, label: str, *, background: str,
        text: str = NAVY, size: float = 10) -> None:
    from matplotlib.patches import FancyBboxPatch

    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0,rounding_size=.018",
        facecolor=background, edgecolor=RULE if background != NAVY else NAVY,
        linewidth=.8, zorder=3,
    ))
    ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", color=text,
            fontsize=size, weight="bold", zorder=4)


def arrow(ax: Any, start: tuple[float, float], end: tuple[float, float], color: str,
          *, curve: float = 0) -> None:
    from matplotlib.patches import FancyArrowPatch

    ax.add_patch(FancyArrowPatch(
        start, end, arrowstyle="-|>", mutation_scale=12, color=color,
        connectionstyle=f"arc3,rad={curve}", linewidth=1.35, shrinkA=0, shrinkB=0,
    ))


def pipeline(fig: Any, values: dict[str, Any]) -> None:
    title(fig, "From source to publication", "Generate projections from the canonical records and verify their release closure.")
    ax = diagram(fig, (.06, .17, .88, .57))
    box(ax, .01, .39, .25, .25, "Canonical source\nJSON records", background=NAVY, text=IVORY)
    box(ax, .355, .39, .29, .25, "Validate source\nGenerate projections", background=PALE_TEAL)
    outputs = (
        (.76, "JSON graph and CSV"),
        (.45, "Offline term browser"),
        (.14, "Manuscript and figures"),
    )
    arrow(ax, (.26, .515), (.35, .515), TEAL)
    for y, label in outputs:
        arrow(ax, (.645, .515), (.743, y + .09), TEAL)
        box(ax, .747, y, .25, .18, label, background=PALE_TEAL, size=9)
    ax.text(.50, .25, "Check links, schema,\ncounts and artifact hashes", ha="center", va="top", color=MUTED)
    footer(fig, f"The release manifest records {len(values['currentRelease']['artifacts'])} current artifact hashes. "
                "The manuscript records its own render provenance.")


def term_composition(fig: Any, values: dict[str, Any], source: dict[str, Any], *, plate: bool) -> None:
    total = values["counts"]["terms"]
    tags = values["counts"]["tags"]
    lists = tuple(values["lists"])
    order = (*[name for name in LISTS if name in lists], *[name for name in lists if name not in LISTS])
    source_terms = source["terms"]
    title(fig, "Curation lists and tag coverage", f"Release {values['release']['version']} contains {total} terms and {tags} distinct tags.")
    ax = diagram(fig, (.06, .20 if plate else .18, .88, .55))
    ax.text(.00, .96, "Curation list", color=MUTED, weight="bold", fontsize=9)
    ax.text(.78, .96, "Tagged / total", color=MUTED, weight="bold", fontsize=9)
    ax.plot([0, 1], [.90, .90], color=RULE, linewidth=.8)
    scale = max(values["lists"].values(), default=1) or 1
    spacing = .72 / max(len(order), 1)
    bar_height = min(.09, spacing * .36)
    for index, name in enumerate(order):
        count = values["lists"][name]
        tagged = sum(term["list"] == name and term["tag"] is not None for term in source_terms)
        y = .80 - index * spacing
        ax.text(.00, y, name, va="center", weight="bold", fontsize=11)
        ax.barh(y, count / scale * .46, left=.27, height=bar_height, color=LIGHT)
        ax.barh(y, tagged / scale * .46, left=.27, height=bar_height, color=TEAL)
        ax.text(.78, y, f"{tagged} / {count}", va="center", fontsize=11)
    ax.plot([0, 1], [.15, .15], color=RULE, linewidth=.8)
    ax.barh(.035, .04, left=0, height=.07, color=TEAL)
    ax.text(.055, .035, "Tagged", va="center", color=MUTED)
    ax.barh(.035, .04, left=.26, height=.07, color=LIGHT)
    ax.text(.315, .035, "Untagged", va="center", color=MUTED)
    footer(fig, "Bar length shows the list size. The teal segment counts terms with an assigned tag.")


def centered_rows(count: int, *, middle: float, span: float) -> Iterable[float]:
    if count == 1:
        yield middle
    elif count > 1:
        for index in range(count):
            yield middle + span / 2 - span * index / (count - 1)


def relation_structure(fig: Any, values: dict[str, Any], source: dict[str, Any], *, plate: bool) -> None:
    terms = {term["id"]: term for term in source["terms"]}
    relation_pairs = [
        (term["id"], edge["target"]) for term in terms.values() for edge in term["relations"]
    ]
    seed_id = GRAPH_SEED
    if seed_id not in terms:
        degree = Counter(endpoint for pair in relation_pairs for endpoint in pair)
        seed_id = min(terms, key=lambda key: (-degree[key], key))
    seed = terms[seed_id]
    incoming = Counter(start for start, end in relation_pairs if end == seed_id)
    outgoing = Counter(end for start, end in relation_pairs if start == seed_id)
    both = set(incoming) & set(outgoing)
    # Lay out every adjacent term once. A reciprocal pair gets opposing arrows.
    left = sorted(set(incoming) - both, key=lambda key: (terms[key]["term"].casefold(), key))
    right = sorted(set(outgoing) - both, key=lambda key: (terms[key]["term"].casefold(), key))
    reciprocal = sorted(both, key=lambda key: (terms[key]["term"].casefold(), key))
    incoming_count = incoming.total()
    outgoing_count = outgoing.total()
    edges = incoming_count + outgoing_count
    neighbors = len(set(incoming) | set(outgoing))
    title(fig, f"A neighborhood of {seed['term']}",
          f"{neighbors} distinct neighbors · {incoming_count} incoming and {outgoing_count} outgoing edges · "
          f"{edges} of {values['counts']['relations']} release edges shown")
    ax = diagram(fig, (.062, .20, .876, .54 if plate else .51))
    ax.text(.01, 1.025, "Incoming only", weight="bold", color=MUTED, fontsize=9, clip_on=False)
    ax.text(.99, 1.025, "Outgoing only", weight="bold", color=MUTED, fontsize=9, ha="right", clip_on=False)
    box(ax, .345, .442, .28, .17, fill(seed["term"], 19), background=NAVY, text=IVORY, size=12)
    for nodes, x_start, width, is_incoming in ((left, .01, .24, True), (right, .75, .24, False)):
        height = min(.10, .62 / max(len(nodes), 1))
        rows = centered_rows(len(nodes), middle=.53, span=min(.78, .15 * (len(nodes) - 1)))
        endpoints = centered_rows(len(nodes), middle=.53, span=.11)
        for key, y, end_y in zip(nodes, rows, endpoints):
            weight = incoming[key] if is_incoming else outgoing[key]
            label = terms[key]["term"]
            if weight > 1:
                label = f"{label} (×{weight})"
            box(ax, x_start, y - height / 2, width, height, fill(label, 21),
                background=PALE_AMBER if is_incoming else PALE_TEAL, size=9.5)
            if is_incoming:
                arrow(ax, (.25, y), (.34, end_y), AMBER)
            else:
                arrow(ax, (.625, end_y), (.745, y), TEAL)
    reciprocal_width = min(.23, .48 / max(len(reciprocal), 1))
    for key, x in zip(reciprocal, centered_rows(len(reciprocal), middle=.485, span=.40)):
        label = fill(terms[key]["term"], 20)
        if incoming[key] > 1 or outgoing[key] > 1:
            label += f"\n{incoming[key]} in · {outgoing[key]} out"
        box(ax, x - reciprocal_width / 2, .105, reciprocal_width, .115, label, background=LIGHT, size=9.5)
        arrow(ax, (.47, .442), (x - .032, .225), TEAL, curve=.16)
        arrow(ax, (x + .032, .22), (.50, .437), AMBER, curve=.16)
    if reciprocal:
        ax.text(.485, .035, "Both directions", ha="center", color=MUTED, fontsize=9, weight="bold")
    footer(fig, "Arrows follow the canonical source-to-target direction.\n"
                "Only edges incident to the focal term are shown.")


def metadata_completeness(fig: Any, values: dict[str, Any], *, plate: bool) -> None:
    total = values["counts"]["terms"]
    title(fig, "Coverage of descriptive fields", f"Populated records out of {total} terms in release {values['release']['version']}.")
    ax = diagram(fig, (.06, .23 if plate else .20, .88, .54))
    ax.text(.00, .96, "Field", color=MUTED, weight="bold", fontsize=9)
    ax.text(1.0, .96, "Count / coverage", color=MUTED, weight="bold", fontsize=9, ha="right")
    ax.plot([0, 1], [.90, .90], color=RULE, linewidth=.8)
    for index, (label, key) in enumerate(FIELDS):
        present = total - values["missing"][key]
        fraction = present / total if total else 0
        y = .80 - index * .165
        ax.text(0, y, label, va="center", fontsize=10.5)
        ax.barh(y, .44, left=.32, height=.065, color=LIGHT)
        ax.barh(y, fraction * .44, left=.32, height=.065, color=TEAL)
        ax.text(1, y, f"{present} / {fraction:.1%}", va="center", ha="right", weight="bold", fontsize=10.5)
    if plate:
        key = diagram(fig, (.06, .11, .88, .09))
        key.plot([0, 1], [.98, .98], color=RULE, linewidth=.8)
        key.text(0, .41, "Canonical JSON", va="center", weight="bold")
        key.text(.49, .41, "Export and browser", va="center")
        arrow(key, (.27, .41), (.46, .41), TEAL)
    footer(fig, "Coverage measures the presence of stored fields.")


def release_history(fig: Any, values: dict[str, Any]) -> None:
    title(fig, "Release lineage", "Manifest order. Historical records identify preserved evidence for each release.")
    ax = diagram(fig, (.062, .24, .876, .50))
    items = values["historicalReleases"]
    interval = .86 / max(len(items) - 1, 1)
    ax.plot([.07, .07 + interval * (len(items) - 1)], [.55, .55], color=RULE, linewidth=2)
    for index, item in enumerate(items):
        x = .07 + interval * index
        current = item["status"] == "current"
        color = TEAL if current else AMBER
        ax.scatter([x], [.55], s=78, zorder=3, color=color, edgecolors=IVORY, linewidth=2)
        ax.text(x, .73, item["version"], ha="center", color=NAVY, fontsize=16, weight="bold")
        ax.text(x, .43, fill(item["label"], 16), ha="center", va="top", color=NAVY, fontsize=10)
        ax.text(x, .08, "Current" if current else "Archived", ha="center", color=MUTED, fontsize=9)
    footer(fig, "Spacing represents release order. The manifest records dates where available.")


def validation_integrity(fig: Any, values: dict[str, Any]) -> None:
    current = values["currentRelease"]
    title(fig, "Evidence bound to the release", f"Current release {current['version']} · {len(current['artifacts'])} artifact digests recorded in the manifest")
    ax = diagram(fig, (.06, .16, .88, .56))
    rows = (
        ("Source schema", values["source"]["schema"]),
        ("Structured records", f"{values['counts']['terms']} terms · {values['counts']['tags']} tags"),
        ("Directed export graph", f"{values['counts']['edges']} explicit edges"),
        ("Source SHA-256", f"{values['source']['sha256'][:20]}…"),
        ("Current artifact hashes", f"{len(current['artifacts'])} full SHA-256 digests in releases.json"),
    )
    for index, (label, value) in enumerate(rows):
        y = .93 - index * .20
        ax.plot([0, 1], [y + .085, y + .085], color=RULE, linewidth=.8, clip_on=False)
        ax.text(0, y, label, weight="bold", va="center", fontsize=10.5)
        ax.text(.39, y, value, va="center", fontsize=10.5)
    footer(fig, "The manifest stores complete digests for verification against the release files.")


def figure_bytes(name: str, values: dict[str, Any], source: dict[str, Any]) -> bytes:
    """Render a body figure or its portrait variant with bundled fonts and a fixed canvas."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from matplotlib.style import context

    plate = name in PLATES
    design = PLATES.get(name, name)
    with context(["default", FIGURE_RC]):
        fig = Figure(figsize=(7, 7) if plate else (8, 4.5))
        FigureCanvasAgg(fig)
        if design == "pipeline_provenance":
            pipeline(fig, values)
        elif design == "term_composition":
            term_composition(fig, values, source, plate=plate)
        elif design == "relation_structure":
            relation_structure(fig, values, source, plate=plate)
        elif design == "metadata_completeness":
            metadata_completeness(fig, values, plate=plate)
        elif design == "release_history":
            release_history(fig, values)
        elif design == "validation_integrity":
            validation_integrity(fig, values)
        else:
            raise ValueError(f"unknown manuscript figure: {name}")
        buffer = io.BytesIO()
        fig.savefig(buffer, format="png", metadata={"Software": "Active Inference Ontology manuscript generator", "Title": name})
        return buffer.getvalue()
