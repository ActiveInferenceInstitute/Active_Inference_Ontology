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
ARCHIVE = "#596E7E"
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
    fig.text(.06, .94, heading, fontfamily="DejaVu Serif", fontsize=21, weight="bold", va="top")
    fig.text(.06, .855, deck, color=MUTED, fontsize=10, va="top")


def footer(fig: Any, note: str) -> None:
    fig.text(.06, .035, note, color=MUTED, fontsize=9, va="bottom", linespacing=1.45)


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
    title(fig, "From source to publication", "The verified release supplies the data for a separate manuscript render.")
    ax = diagram(fig, (.06, .12, .88, .66))
    releases = len(values["currentRelease"]["artifacts"])
    counts = values["counts"]
    for heading, y, labels, backgrounds in (
        ("Ontology release", .58, (
            f"Canonical JSON\n{counts['terms']} records",
            "Check and generate\nJSON, CSV, browser",
            f"Release manifest\n{releases} artifact digests",
        ), (NAVY, PALE_TEAL, PALE_TEAL)),
        ("Manuscript publication", .07, (
            "Release evidence\nand authored text",
            "Render formats\nPDF, HTML, DOCX, EPUB",
            "Manuscript manifest\n4 format receipts",
        ), (PALE_AMBER, PALE_AMBER, PALE_AMBER)),
    ):
        ax.text(0, y + .31, heading, color=MUTED, weight="bold", fontsize=10)
        for x, label, color in zip((0, .355, .71), labels, backgrounds):
            box(ax, x, y, .29, .22, label, background=color, text=IVORY if color == NAVY else NAVY)
        arrow(ax, (.293, y + .11), (.352, y + .11), TEAL)
        arrow(ax, (.648, y + .11), (.707, y + .11), TEAL)
    ax.plot([.855, .855, .28], [.575, .49, .49], color=TEAL, linewidth=1.35)
    arrow(ax, (.28, .49), (.28, .295), TEAL)
    footer(fig, "Release hashes bind the data files. Render receipts bind inputs and outputs for each publication format.")


def list_order(values: dict[str, Any]) -> tuple[str, ...]:
    lists = values["lists"]
    return (*[name for name in LISTS if name in lists], *[name for name in lists if name not in LISTS])


def scale_ticks(maximum: int, bins: int = 4) -> list[int]:
    from matplotlib.ticker import MaxNLocator

    locator = MaxNLocator(nbins=bins, integer=True, steps=[1, 2, 5, 10])
    return [int(tick) for tick in locator.tick_values(0, max(maximum, 1)) if tick >= 0 and tick.is_integer()]


def percentage(present: int, total: int) -> str:
    if not total:
        return "—"
    share = present / total
    return f"{share:.0%}" if share in {0, 1} else f"{share:.1%}"


def term_composition(fig: Any, values: dict[str, Any], source: dict[str, Any], *, plate: bool) -> None:
    total = values["counts"]["terms"]
    tagged_total = sum(values["tags"].values())
    order = list_order(values)
    tagged_by_list = Counter(term["list"] for term in source["terms"] if term["tag"] is not None)
    title(fig, "Curation lists and tag coverage",
          f"{total} terms in release {values['release']['version']} · {tagged_total} tagged ({percentage(tagged_total, total)})")
    ax = diagram(fig, (.06, .51 if plate else .18, .88, .27 if plate else .58))
    ax.text(0, 1.00, "Curation list", color=MUTED, weight="bold", fontsize=9)
    ax.text(.76, 1.00, "Tagged / total", color=MUTED, weight="bold", fontsize=9)
    ticks = scale_ticks(max(values["lists"].values(), default=0))
    scale = ticks[-1]
    left, width = .23, .48
    for tick in ticks:
        x = left + tick / scale * width
        ax.plot([x, x], [.17, .91], color=RULE, linewidth=.65, zorder=0)
        ax.text(x, .105, str(tick), color=MUTED, fontsize=8.8, ha="center")
    ax.text(left + width / 2, .00, "Term records", color=MUTED, fontsize=9, ha="center")
    bar_height = min(.13, .45 / max(len(order), 1))
    for name, y in zip(order, centered_rows(len(order), middle=.56, span=.50)):
        count = values["lists"][name]
        tagged = tagged_by_list[name]
        ax.text(0, y, name, va="center", weight="bold", fontsize=11)
        ax.barh(y, tagged / scale * width, left=left, height=bar_height, color=TEAL)
        ax.barh(y, (count - tagged) / scale * width, left=left + tagged / scale * width,
                height=bar_height, color=LIGHT)
        ax.text(.76, y, f"{tagged} / {count}  ({percentage(tagged, count)})", va="center", fontsize=10)
    footer(fig, "List bars show tagged records in teal and untagged records in light gray.")
    if plate:
        tag_frequency(fig, values["tags"], tagged_total)


def tag_frequency(fig: Any, tags: dict[str, int], total: int) -> None:
    ax = diagram(fig, (.06, .105, .88, .32))
    ax.plot([0, 1], [1.065, 1.065], color=RULE, linewidth=.8, clip_on=False)
    ax.text(0, .98, f"Tag frequency among {total} tagged records", weight="bold", fontsize=11)
    sorted_tags = sorted(tags.items(), key=lambda entry: (-entry[1], entry[0].casefold(), entry[0]))
    max_count = max(tags.values(), default=1)
    for (name, count), y in zip(sorted_tags, centered_rows(len(sorted_tags), middle=.44, span=.75)):
        ax.text(0, y, name, va="center", fontsize=9.7)
        ax.barh(y, .48 * count / max_count, left=.40, height=min(.057, .46 / len(tags)), color=TEAL)
        ax.text(.42 + .48 * count / max_count, y, str(count), va="center", weight="bold", fontsize=9.7)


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
          f"One hop · {neighbors} distinct neighbors · {incoming_count} incoming and {outgoing_count} outgoing edges")
    ax = diagram(fig, (.062, .29 if plate else .25, .876, .49))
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
    graph_locator(fig, values, focal_edges=edges, plate=plate)
    relation_note = "Arrows trace source-to-target direction."
    if set(values["relations"]) == {"mentions"}:
        relation_note = "Arrows trace mentions from connection prose to the matched term."
    footer(fig, relation_note)


def graph_locator(fig: Any, values: dict[str, Any], *, focal_edges: int, plate: bool) -> None:
    ax = diagram(fig, (.06, .097 if plate else .09, .88, .16 if plate else .13))
    counts = values["counts"]
    graph = values["graph"]
    ax.plot([0, 1], [1, 1], color=RULE, linewidth=.8)
    for x, label, count, total in (
        (0, "Terms with any edge", graph["incidentTerms"], counts["terms"]),
        (.52, "Edges in this view", focal_edges, counts["relations"]),
    ):
        ax.text(x, .72, label, va="center", color=MUTED, fontsize=9, weight="bold")
        ax.text(x, .38, f"{count} of {total} ({percentage(count, total)})", va="center", fontsize=11, weight="bold")
        ax.barh(.09, .46, height=.11, left=x, color=LIGHT)
        ax.barh(.09, .46 * count / total if total else 0, height=.11, left=x, color=TEAL)
    if plate:
        fig.text(.06, .063,
                 f"Full graph: {graph['sources']} distinct sources · {graph['targets']} distinct targets · "
                 f"{graph['reciprocalPairs']} reciprocal pairs", color=MUTED, fontsize=9, va="bottom")


def metadata_completeness(fig: Any, values: dict[str, Any], *, plate: bool) -> None:
    total = values["counts"]["terms"]
    choices = list_order(values)
    aggregates = {"terms": total, **{key: total - values["missing"][key] for _, key in FIELDS}}
    columns = [(name, values["coverageByList"][name]) for name in choices]
    columns.append(("All terms", aggregates))
    title(fig, "Descriptive field coverage by list",
          f"Counts and percentages within each curation list for release {values['release']['version']}.")
    ax = diagram(fig, (.06, .25 if plate else .12, .88, .53 if plate else .66))
    ax.text(.00, .94, "Field", color=MUTED, weight="bold", fontsize=10)
    ax.plot([0, 1], [.82, .82], color=RULE, linewidth=.8)
    col_width = .75 / len(columns)
    for index, (name, counts) in enumerate(columns):
        x = .25 + col_width * index
        midpoint = x + col_width / 2
        numerator_color = NAVY if name == "All terms" else TEAL
        ax.text(midpoint, .94, name, ha="center", weight="bold", fontsize=10)
        ax.text(midpoint, .865, f"n = {counts['terms']}", ha="center", color=MUTED, fontsize=9)
        if name == "All terms":
            ax.plot([x, x], [0, 1], color=RULE, linewidth=.8)
        for (_, key), y in zip(FIELDS, centered_rows(len(FIELDS), middle=.436, span=.61)):
            present = counts[key]
            count = counts["terms"]
            fraction = present / count if count else 0
            width = col_width * .82
            left = midpoint - width / 2
            ax.barh(y - .045, width, left=left, height=.035, color=LIGHT)
            ax.barh(y - .045, fraction * width, left=left, height=.035, color=numerator_color)
            ax.text(midpoint, y + .018, f"{present}  ·  {percentage(present, count)}",
                    ha="center", va="center", fontsize=9.5, weight="bold" if name == "All terms" else "normal")
    for (name, _), y in zip(FIELDS, centered_rows(len(FIELDS), middle=.436, span=.61)):
        ax.text(0, y, name, va="center", fontsize=10.5)
        ax.plot([0, 1], [y - .09, y - .09], color=RULE, linewidth=.55)
    if plate:
        paths = {artifact["kind"]: artifact["path"] for artifact in values["currentRelease"]["artifacts"]}
        lookup = diagram(fig, (.06, .10, .88, .12))
        lookup.plot([0, 1], [.99, .99], color=RULE, linewidth=.8)
        lookup.text(0, .72, "Locate the same term by stable ID", va="center", weight="bold")
        for index, (label, path) in enumerate((
            ("Canonical source", values["source"]["path"]),
            ("Structured export", paths["export"]),
            ("Offline browser", paths["site"]),
        )):
            x = .333 * index
            lookup.text(x, .38, label, weight="bold", fontsize=9.3)
            lookup.text(x, .095, path, color=MUTED, fontfamily="DejaVu Sans Mono", fontsize=8.6)
    footer(fig, "Each cell gives the populated record count and the share of its column denominator.")


def release_history(fig: Any, values: dict[str, Any]) -> None:
    title(fig, "Evidence across releases", "Artifact counts summarize files tracked for each release in manifest order.")
    ax = diagram(fig, (.06, .28, .88, .48))
    items = values["historicalReleases"]
    maximum = max(item["artifactCount"] for item in items)
    ticks = scale_ticks(maximum)
    scale = ticks[-1]
    step = .89 / len(items)
    for tick in ticks:
        y = tick / scale * .90
        ax.plot([.10, 1], [y, y], color=RULE, linewidth=.7, zorder=0)
        ax.text(.072, y, str(tick), color=MUTED, va="center", ha="right", fontsize=9)
    ax.text(.00, .45, "Tracked artifacts", color=MUTED, va="center", ha="left", rotation=90, fontsize=9)
    for index, item in enumerate(items):
        x = .10 + step * (index + .5)
        current = item["status"] == "current"
        color = TEAL if current else ARCHIVE
        count = item["artifactCount"]
        height = count / scale * .90
        ax.bar(x, height, width=step * .64, color=color)
        ax.text(x, height + .035, str(count), ha="center", color=NAVY, fontsize=11, weight="bold")
        ax.text(x, -.12, item["version"], ha="center", color=NAVY, fontsize=12, weight="bold")
        ax.text(x, -.24, item["date"] or "Date unrecorded", ha="center", color=MUTED, fontsize=9)
        ax.text(x, -.36, "Current" if current else "Archived", ha="center", color=color, fontsize=9, weight="bold")
    footer(fig, "Horizontal spacing follows release order. Dates are shown where recorded in the manifest.")


def validation_integrity(fig: Any, values: dict[str, Any]) -> None:
    current = values["currentRelease"]
    summary = current["validationSummary"]
    artifacts = current["artifacts"]
    title(fig, f"Release {current['version']} hash inventory",
          f"Manifest records {len(artifacts)} digests and reports validation as {summary['status']}.")
    ax = diagram(fig, (.06, .15, .88, .63))
    ax.text(0, .96, "Kind", weight="bold", color=MUTED, fontsize=9)
    ax.text(.22, .96, "Release artifact path", weight="bold", color=MUTED, fontsize=9)
    ax.text(.78, .96, "SHA-256 prefix", weight="bold", color=MUTED, fontsize=9)
    ax.plot([0, 1], [.90, .90], color=RULE, linewidth=.8)
    names = {"source": "Source", "export": "JSON export", "spreadsheet-export": "CSV export",
             "site": "Browser", "schema": "Schema"}
    for index, (artifact, y) in enumerate(zip(artifacts, centered_rows(len(artifacts), middle=.44, span=.76))):
        if index % 2 == 0:
            ax.barh(y, 1, height=min(.116, .70 / len(artifacts)), color=PALE_TEAL)
        kind = artifact["kind"]
        ax.text(.008, y, names.get(kind, kind), va="center", weight="bold", fontsize=9)
        ax.text(.22, y, artifact["path"], va="center", fontfamily="DejaVu Sans Mono", fontsize=9)
        ax.text(.78, y, f"{artifact['sha256'][:12]}…", va="center", fontfamily="DejaVu Sans Mono", fontsize=9)
    footer(fig, f"The recorded summary covers {summary['termCount']} terms, {summary['tagCount']} tags and "
                f"{summary['relationCount']} relations. Full digests are in releases.json.")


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
