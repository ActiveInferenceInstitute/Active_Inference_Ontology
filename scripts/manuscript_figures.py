"""Render source-derived figures for the Active Inference Ontology manuscript."""

from __future__ import annotations

import io
from collections import Counter
from collections.abc import Iterable
from textwrap import fill
from typing import Any

PAPER = "#FFFFFF"
INK = "#111111"
RED = "#B41218"
CHARCOAL = "#212121"
MUTED = "#404040"
RULE = "#A9A9A9"
TINT = "#FBECEC"
PANEL = "#F0F0F0"
LIGHT = "#DDDDDD"
ARCHIVE = "#595959"
GRAPH_SEED = "term-active-inference"
EXAMPLE_TERM = "term-accuracy"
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
    "figure.facecolor": PAPER,
    "savefig.facecolor": PAPER,
    "axes.facecolor": PAPER,
    "text.color": INK,
    "text.hinting": "default",
}
PLATES = ("vocabulary_portrait", "term_network", "reading_guide", "gnn_bridge")


def title(fig: Any, heading: str, deck: str) -> None:
    from matplotlib.lines import Line2D

    fig.add_artist(Line2D([.06, .94], [.971, .971], transform=fig.transFigure, color=RED, linewidth=2.1))
    fig.text(.06, .94, heading, fontfamily="DejaVu Serif", fontsize=20, weight="bold", va="top")
    fig.text(.06, .855, deck, color=MUTED, fontsize=10, va="top")


def footer(fig: Any, note: str) -> None:
    fig.text(.06, .035, note, color=MUTED, fontsize=9, va="bottom", linespacing=1.45)


def diagram(fig: Any, bounds: tuple[float, float, float, float]) -> Any:
    ax = fig.add_axes(bounds, xlim=(0, 1), ylim=(0, 1))
    ax.set_axis_off()
    return ax


def box(ax: Any, x: float, y: float, w: float, h: float, label: str, *, background: str,
        text: str = INK, size: float = 10) -> None:
    from matplotlib.patches import FancyBboxPatch

    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="square,pad=0",
        facecolor=background, edgecolor=RULE if background != INK else INK,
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
    title(fig, "From source to publication", "The release gate supplies a verified input set for the manuscript.")
    ax = diagram(fig, (.06, .15, .88, .62))
    for heading, y, entries in (
        ("Ontology release", .59, (
            ("Validate the source", f"Schema and {values['counts']['terms']} terms"),
            ("Generate projections", "JSON export, CSV and browser"),
            ("Verify the release", "Freshness and manifest hashes"),
        )),
        ("Manuscript publication", .10, (
            ("Assemble inputs", "Verified release and authored text"),
            ("Resolve and render", "Figures, text and four formats"),
            ("Verify the publication", "Output digests and receipts"),
        )),
    ):
        ax.text(0, y + .32, heading, color=RED, weight="bold", fontsize=11)
        ax.plot([0, 1], [y + .27, y + .27], color=RULE, linewidth=.75)
        for x, (label, explanation) in zip((0, .36, .72), entries):
            ax.text(x, y + .14, label, weight="bold", va="center", fontsize=10.4)
            ax.text(x, y + .035, explanation, color=MUTED, va="center", fontsize=8.8)
        arrow(ax, (.282, y + .14), (.34, y + .14), RED)
        arrow(ax, (.642, y + .14), (.70, y + .14), RED)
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


def term_composition(fig: Any, values: dict[str, Any], source: dict[str, Any]) -> None:
    total = values["counts"]["terms"]
    tagged_total = sum(values["tags"].values())
    tagged_by_list = Counter(term["list"] for term in source["terms"] if term["tag"] is not None)
    order = list_order(values)
    title(fig, "Where the tagged terms occur",
          f"List shares of all {total} terms and of the {tagged_total} tagged terms.")
    ax = diagram(fig, (.06, .17, .88, .61))
    left, width = .23, .48
    ax.text(0, .97, "Curation list", color=MUTED, weight="bold", fontsize=9.5)
    for x, name, color, marker, face in (
        (.745, "All terms", ARCHIVE, "o", PAPER),
        (.889, "Tagged", RED, "D", RED),
    ):
        ax.scatter([x], [.98], s=41, marker=marker, facecolors=face, edgecolors=color, linewidth=1.3)
        ax.text(x + .024, .98, name, color=MUTED, weight="bold", va="center", fontsize=9)
    for tick in (0, 25, 50, 75, 100):
        x = left + tick / 100 * width
        ax.plot([x, x], [.17, .88], color=RULE, linewidth=.65, zorder=0)
        ax.text(x, .085, f"{tick}%", ha="center", color=MUTED, fontsize=9)
    for name, y in zip(order, centered_rows(len(order), middle=.54, span=.50)):
        count = values["lists"][name]
        tagged = tagged_by_list[name]
        x_all = left + (count / total if total else 0) * width
        x_tagged = left + (tagged / tagged_total if tagged_total else 0) * width
        ax.text(0, y, name, va="center", weight="bold", fontsize=11)
        if total and tagged_total:
            ax.plot([x_all, x_tagged], [y, y], color=RULE, linewidth=1.6)
        if total:
            ax.scatter([x_all], [y], s=74, facecolors=PAPER, edgecolors=ARCHIVE, linewidth=1.6, zorder=3)
        if tagged_total:
            ax.scatter([x_tagged], [y], s=45, marker="D", color=RED, zorder=4)
        ax.text(.754, y, percentage(count, total), va="center", fontsize=10.5)
        ax.text(.899, y, percentage(tagged, tagged_total), color=RED, va="center", weight="bold", fontsize=10.5)
    footer(fig, "Percentages use separate denominators for all terms and tagged terms.")


def vocabulary_portrait(fig: Any, values: dict[str, Any], source: dict[str, Any]) -> None:
    total = values["counts"]["terms"]
    tagged_total = sum(values["tags"].values())
    order = list_order(values)
    tagged_by_list = Counter(term["list"] for term in source["terms"] if term["tag"] is not None)
    title(fig, "Tag coverage by curation list",
          f"{total} terms in release {values['release']['version']} · {tagged_total} tagged ({percentage(tagged_total, total)})")
    ax = diagram(fig, (.06, .51, .88, .27))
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
        ax.barh(y, tagged / scale * width, left=left, height=bar_height, color=RED)
        ax.barh(y, (count - tagged) / scale * width, left=left + tagged / scale * width,
                height=bar_height, color=LIGHT)
        ax.text(.76, y, f"{tagged} / {count}  ({percentage(tagged, count)})", va="center", fontsize=10)
    footer(fig, f"Red marks tagged records. Core contributes {tagged_by_list['Core']} of "
           f"{tagged_total} tagged records.")
    tag_frequency(fig, values["tags"], tagged_total)


def tag_frequency(fig: Any, tags: dict[str, int], total: int) -> None:
    ax = diagram(fig, (.06, .105, .88, .32))
    ax.plot([0, 1], [1.065, 1.065], color=RULE, linewidth=.8, clip_on=False)
    ax.text(0, .98, f"Tag frequency among {total} tagged records", weight="bold", fontsize=11)
    sorted_tags = sorted(tags.items(), key=lambda entry: (-entry[1], entry[0].casefold(), entry[0]))
    max_count = max(tags.values(), default=1)
    for (name, count), y in zip(sorted_tags, centered_rows(len(sorted_tags), middle=.44, span=.75)):
        ax.text(0, y, name, va="center", fontsize=9.7)
        ax.barh(y, .48 * count / max_count, left=.40, height=min(.057, .46 / len(tags)), color=RED)
        ax.text(.42 + .48 * count / max_count, y, str(count), va="center", weight="bold", fontsize=9.7)


def centered_rows(count: int, *, middle: float, span: float) -> Iterable[float]:
    if count == 1:
        yield middle
    elif count > 1:
        for index in range(count):
            yield middle + span / 2 - span * index / (count - 1)


def relation_structure(fig: Any, values: dict[str, Any]) -> None:
    from matplotlib.patches import Rectangle

    mixing = values["mixing"]
    order = mixing["lists"]
    total = values["counts"]["relations"]
    title(fig, "Where directed relations go",
          f"{total} recorded edges grouped by source and target curation list.")
    ax = diagram(fig, (.06, .12, .88, .65))
    left, width = .21, .58
    step = width / len(order)
    ax.text(0, .79, "Source list", color=MUTED, weight="bold", fontsize=9.5)
    ax.text(left + width / 2, .925, "Target list", color=MUTED, weight="bold", fontsize=9.5, ha="center")
    ax.text(.90, .79, "Outgoing", color=MUTED, weight="bold", fontsize=9.5, ha="center")
    for index, name in enumerate(order):
        center = left + (index + .5) * step
        ax.text(center, .79, name, weight="bold", fontsize=10, ha="center")
        ax.text(center, .034, str(mixing["incoming"][name]), color=RED, weight="bold",
                fontsize=11.5, ha="center", va="center")
    for name, y in zip(order, centered_rows(len(order), middle=.43, span=.46)):
        row_total = mixing["outgoing"][name]
        ax.text(0, y, name, va="center", weight="bold", fontsize=10.5)
        ax.text(.90, y, str(row_total), color=RED, va="center", ha="center", weight="bold", fontsize=11.5)
        for index, dst in enumerate(order):
            count = mixing["counts"][name][dst]
            x = left + index * step
            height = min(.205, .66 / len(order))
            alpha = .06 + .29 * (count / row_total if row_total else 0)
            ax.add_patch(Rectangle((x + .004, y - height / 2), step - .008, height,
                                   facecolor=RED, alpha=alpha, edgecolor="none"))
            ax.text(x + step / 2, y + .027, str(count), weight="bold", fontsize=12,
                    ha="center", va="center")
            ax.text(x + step / 2, y - .045, percentage(count, row_total), color=MUTED,
                    fontsize=9.3, ha="center", va="center")
    ax.plot([0, 1], [.084, .084], color=RULE, linewidth=.7)
    ax.text(0, .034, "Incoming", color=MUTED, weight="bold", fontsize=9.5, va="center")
    ax.text(.90, .034, str(total), color=RED, weight="bold", fontsize=11.5, ha="center", va="center")
    footer(fig, "Cells show edge counts and shares of row totals. Dashes mark rows with zero outgoing edges.")


def term_network(fig: Any, values: dict[str, Any], source: dict[str, Any]) -> None:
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
    title(fig, f"{seed['term']}, one hop",
          f"{neighbors} distinct neighbors · {incoming_count} incoming and {outgoing_count} outgoing edges")
    ax = diagram(fig, (.062, .29, .876, .49))
    ax.text(.01, 1.025, "Incoming only", weight="bold", color=MUTED, fontsize=9, clip_on=False)
    ax.text(.99, 1.025, "Outgoing only", weight="bold", color=MUTED, fontsize=9, ha="right", clip_on=False)
    box(ax, .345, .442, .28, .17, fill(seed["term"], 19), background=INK, text=PAPER, size=12)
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
                background=PANEL if is_incoming else TINT, size=9.5)
            if is_incoming:
                arrow(ax, (.25, y), (.34, end_y), CHARCOAL)
            else:
                arrow(ax, (.625, end_y), (.745, y), RED)
    reciprocal_width = min(.23, .48 / max(len(reciprocal), 1))
    for key, x in zip(reciprocal, centered_rows(len(reciprocal), middle=.485, span=.40)):
        label = fill(terms[key]["term"], 20)
        if incoming[key] > 1 or outgoing[key] > 1:
            label += f"\n{incoming[key]} in · {outgoing[key]} out"
        box(ax, x - reciprocal_width / 2, .105, reciprocal_width, .115, label, background=LIGHT, size=9.5)
        arrow(ax, (.47, .442), (x - .032, .225), RED, curve=.16)
        arrow(ax, (x + .032, .22), (.50, .437), CHARCOAL, curve=.16)
    if reciprocal:
        ax.text(.485, .035, "Both directions", ha="center", color=MUTED, fontsize=9, weight="bold")
    graph_locator(fig, values, focal_edges=edges)
    relation_note = "Arrows trace source-to-target direction."
    if set(values["relations"]) == {"mentions"}:
        relation_note = "Arrows trace mentions from connection prose to the matched term."
    footer(fig, relation_note)


def graph_locator(fig: Any, values: dict[str, Any], *, focal_edges: int) -> None:
    ax = diagram(fig, (.06, .097, .88, .16))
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
        ax.barh(.09, .46 * count / total if total else 0, height=.11, left=x, color=RED)
    fig.text(.06, .063, f"Full graph: {graph['sources']} distinct sources · {graph['targets']} distinct targets · "
             f"{graph['reciprocalPairs']} reciprocal pairs", color=MUTED, fontsize=9, va="bottom")


def metadata_completeness(fig: Any, values: dict[str, Any]) -> None:
    total = values["counts"]["terms"]
    choices = list_order(values)
    aggregates = {"terms": total, **{key: total - values["missing"][key] for _, key in FIELDS}}
    columns = [(name, values["coverageByList"][name]) for name in choices]
    columns.append(("All terms", aggregates))
    title(fig, "Descriptive field coverage by list",
          f"Counts and percentages within each curation list for release {values['release']['version']}.")
    ax = diagram(fig, (.06, .12, .88, .66))
    ax.text(.00, .94, "Field", color=MUTED, weight="bold", fontsize=10)
    ax.plot([0, 1], [.82, .82], color=RULE, linewidth=.8)
    col_width = .75 / len(columns)
    for index, (name, counts) in enumerate(columns):
        x = .25 + col_width * index
        midpoint = x + col_width / 2
        numerator_color = INK if name == "All terms" else RED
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
    footer(fig, "Each cell gives the populated record count and the share of its column denominator.")


def reading_guide(fig: Any, values: dict[str, Any], source: dict[str, Any]) -> None:
    terms = {entry["id"]: entry for entry in source["terms"]}
    term = terms[EXAMPLE_TERM] if EXAMPLE_TERM in terms else terms[min(terms)]
    paths = {artifact["kind"]: artifact["path"] for artifact in values["currentRelease"]["artifacts"]}
    title(fig, "What does a name establish?",
          "Use the stable ID to locate the same term in the source, export and browser.")
    ax = diagram(fig, (.06, .09, .88, .69))
    ax.text(0, .945, term["term"], fontfamily="DejaVu Serif", fontsize=20, weight="bold")
    ax.text(1, .945, term["id"], ha="right", color=RED, fontfamily="DejaVu Sans Mono",
            fontsize=12, weight="bold")
    provenance = term["provenance"]
    ax.text(0, .876, f"{provenance['sourceFile']}  ·  row {provenance['sourceRow']}  ·  {term['list']}",
            color=MUTED, fontsize=10)
    ax.text(0, .782, f"“{term['connectionsText']}”", fontsize=13, fontfamily="DejaVu Serif")
    mentions = sorted({terms[edge["target"]]["term"] for edge in term["relations"] if edge["type"] == "mentions"},
                      key=str.casefold)
    ax.text(0, .713, "Mention targets", color=RED, fontsize=10, weight="bold")
    ax.text(.3, .713, "   /   ".join(mentions), fontsize=11)
    for x, label, path in (
        (0, "Source", values["source"]["path"]),
        (.39, "Export", paths["export"]),
        (.70, "Browser", paths["site"]),
    ):
        ax.text(x, .617, label, weight="bold", fontsize=10)
        ax.text(x, .567, path, color=MUTED, fontfamily="DejaVu Sans Mono", fontsize=8.5)
    ax.plot([0, 1], [.505, .505], color=INK, linewidth=1.15)
    ax.text(0, .417, "Three objectives, three records", weight="bold", fontsize=14)
    ax.text(0, .342, "Objective", color=MUTED, fontsize=10)
    ax.text(.215, .342, "Quantity being evaluated", color=MUTED, fontsize=10)
    ax.text(1, .342, "Nats", color=MUTED, fontsize=10, ha="right")
    for y, key, role in ((.245, "VFE", "Observed outcome"),
                         (.146, "EFE", "Policy forecast"),
                         (.047, "GFE", "Observation and candidate future")):
        row = values["functionalExample"][key]
        ax.text(0, y, key, color=RED, weight="bold", fontsize=12)
        ax.text(.215, y, role, fontsize=10)
        ax.text(1, y, f"{row['nats']:.6f}", fontfamily="DejaVu Sans Mono", fontsize=10, ha="right")
    footer(fig, "One policy, two states and a revealing future sensor. Scores have different inputs.")


def gnn_bridge(fig: Any, values: dict[str, Any]) -> None:
    """Count declarations by both match decisions and show a shared stable ID."""
    from math import ceil, sqrt

    counts = values["analysis"]
    total = values["gnn"]["declaredLabels"]
    matches = values["gnnMatches"]
    identifier = matches["Preference"]
    if identifier != matches["Preferences"]:
        raise ValueError("review the shared-ID example against the current GNN vocabulary")
    groups = (
        ("Both rules", "SHARED", INK, "o"),
        ("Bridge only", "BRIDGE_ONLY", RED, "D"),
        ("Baseline only", "CASEFOLD_ONLY", CHARCOAL, "s"),
        ("Neither rule", "NEITHER", MUTED, "o"),
    )
    title(fig, f"{len(matches)} of {total} labels resolve",
          "Both rules require a unique label or alias. The bridge strips spaces and punctuation.")
    ax = diagram(fig, (.06, .09, .88, .69))
    ax.text(.0, .976, f"{total} declared labels", fontsize=12, weight="bold")
    ax.text(.52, .976, "Unique match under", fontsize=12, weight="bold")
    columns = max(ceil(sqrt(total)), 1)
    start = 0
    for index, (name, key, color, marker) in enumerate(groups):
        count = counts[f"GNN_{key}_COUNT"]
        style = {"marker": marker, "s": 79, "edgecolors": color, "linewidths": 1.1,
                 "facecolors": PAPER if key == "NEITHER" else color}
        positions = range(start, start + count)
        ax.scatter([.026 + .42 * ((i % columns + .5) / columns) for i in positions],
                   [.925 - .535 * ((i // columns + .5) / columns) for i in positions], **style)
        start += count
        y = .864 - index * .132
        ax.scatter([.544], [y], **style)
        ax.text(.595, y, name, va="center", fontsize=11)
        ax.text(.98, y, str(count), fontsize=14, weight="bold", ha="right", va="center")
    if start != total:
        raise ValueError("GNN match groups must partition the declared labels")
    ax.plot([0, 1], [.36, .36], color=RULE, linewidth=.9)
    ax.text(0, .274, f"{len(matches)} matched labels reach {counts['GNN_TARGET_COUNT']} distinct IDs",
            fontsize=13, weight="bold", color=RED)
    for label, y in (("Preference", .155), ("Preferences", .022)):
        box(ax, .0, y, .35, .098, label, background=TINT, size=11)
        arrow(ax, (.36, y + .049), (.575, .138), RED)
    box(ax, .585, .067, .41, .142, identifier, background=INK, text=PAPER, size=11)
    footer(fig, "A spelling match proposes a link. Check the equation, sign and time horizon before reuse.")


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
        color = RED if current else ARCHIVE
        count = item["artifactCount"]
        height = count / scale * .90
        ax.plot([x, x], [0, height], color=color, linewidth=2, zorder=2)
        ax.scatter([x], [height], s=68, facecolors=RED if current else PAPER, edgecolors=color,
                   linewidth=1.7, zorder=3)
        ax.text(x, height + .045, str(count), ha="center", va="bottom", color=INK, fontsize=11, weight="bold")
        ax.text(x, -.12, item["version"], ha="center", color=INK, fontsize=12, weight="bold")
        ax.text(x, -.24, item["date"] or "Date unrecorded", ha="center", color=MUTED, fontsize=9)
        ax.text(x, -.36, "Current" if current else "Archived", ha="center", color=color, fontsize=9, weight="bold")
    footer(fig, "Horizontal spacing follows release order. Dates are shown where recorded in the manifest.")


def validation_integrity(fig: Any, values: dict[str, Any]) -> None:
    current = values["currentRelease"]
    summary = current["validationSummary"]
    artifacts = current["artifacts"]
    historic = sum(release["artifactCount"] for release in values["historicalReleases"] if release["status"] == "archived")
    kinds = Counter(item["kind"] for item in artifacts)
    projections = kinds["export"] + kinds["spreadsheet-export"] + kinds["site"]
    other = len(artifacts) - kinds["source"] - kinds["schema"] - projections
    groups = [
        ("Canonical source", "Structured term records", kinds["source"]),
        ("Data projections", "JSON export, CSV and offline browser", projections),
        ("JSON schemas", "Source, export and manifest contracts", kinds["schema"]),
    ]
    if other:
        groups.append(("Other release files", "Additional paths in the current manifest", other))
    title(fig, "What the manifest verifies",
          f"SHA-256 inventory · {len(artifacts)} current artifacts and {historic} archived artifacts")
    ax = diagram(fig, (.06, .12, .88, .66))
    ax.text(0, .95, f"Current release {current['version']}", weight="bold", color=RED, fontsize=10.5)
    ax.text(.95, .95, "Digests", ha="right", weight="bold", color=MUTED, fontsize=9.5)
    ax.plot([0, 1], [.88, .88], color=RULE, linewidth=.8)
    for (label, content, count), y in zip(groups, centered_rows(len(groups), middle=.59, span=.41)):
        ax.text(0, y, label, va="center", weight="bold", fontsize=10.5)
        ax.text(.35, y, content, va="center", color=MUTED, fontsize=10)
        ax.text(.95, y, str(count), va="center", ha="right", color=RED, fontsize=11.5, weight="bold")
    ax.plot([0, 1], [.26, .26], color=RULE, linewidth=.8)
    ax.text(0, .16, f"Recorded validation: {summary['status']}", weight="bold", color=RED, fontsize=10.5)
    ax.text(0, .035, f"{summary['termCount']} terms · {summary['tagCount']} tags · "
                     f"{summary['relationCount']} relations", color=MUTED, fontsize=11)
    footer(fig, "The manifest retains file paths and full digests for independent verification.")


def figure_bytes(name: str, values: dict[str, Any], source: dict[str, Any]) -> bytes:
    """Render a body figure or its portrait variant with bundled fonts and a fixed canvas."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from matplotlib.style import context

    with context(["default", FIGURE_RC]):
        fig = Figure(figsize=(7, 7) if name in PLATES else (8, 4.5))
        FigureCanvasAgg(fig)
        if name == "pipeline_provenance":
            pipeline(fig, values)
        elif name == "term_composition":
            term_composition(fig, values, source)
        elif name == "vocabulary_portrait":
            vocabulary_portrait(fig, values, source)
        elif name == "relation_structure":
            relation_structure(fig, values)
        elif name == "term_network":
            term_network(fig, values, source)
        elif name == "metadata_completeness":
            metadata_completeness(fig, values)
        elif name == "reading_guide":
            reading_guide(fig, values, source)
        elif name == "gnn_bridge":
            gnn_bridge(fig, values)
        elif name == "release_history":
            release_history(fig, values)
        elif name == "validation_integrity":
            validation_integrity(fig, values)
        else:
            raise ValueError(f"unknown manuscript figure: {name}")
        buffer = io.BytesIO()
        fig.savefig(buffer, format="png", metadata={"Software": "Active Inference Ontology manuscript generator", "Title": name})
        return buffer.getvalue()
