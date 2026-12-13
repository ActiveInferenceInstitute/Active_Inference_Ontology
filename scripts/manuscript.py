#!/usr/bin/env python3
"""Generate, validate, and render the Active Inference Ontology manuscript."""

from __future__ import annotations

import argparse
import hashlib
import html
import importlib.util
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter
from collections.abc import Iterable
from datetime import UTC, date, datetime
from functools import lru_cache
from importlib import metadata
from pathlib import Path, PurePosixPath
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROOT = Path(__file__).resolve().parents[1]
MANUSCRIPT = ROOT / "docs" / "manuscript"
DATA = MANUSCRIPT / "data"
OUTPUT = MANUSCRIPT / "output"
RESOLVED = OUTPUT / "manuscript"
FIGURES = OUTPUT / "figures"
VARIABLES_PATH = DATA / "manuscript_variables.json"
REGISTRY_PATH = FIGURES / "figure_registry.json"
MANIFEST_PATH = MANUSCRIPT / "artifact-manifest.json"
PANDOC_METADATA = RESOLVED / "pandoc.yaml"
PANDOC_PREAMBLE = RESOLVED / "preamble.tex"
PANDOC_PDF_SOURCE = RESOLVED / "pdf.md"
PANDOC_HTML_COVER = RESOLVED / "cover.html"
PANDOC_DOCX_COVER = RESOLVED / "cover.md"
EDITION_PATH = RESOLVED / "edition.json"
NATIVE_CONFIG = RESOLVED / "template.yaml"
COVER_SVG = FIGURES / "cover.svg"
COVER_PDF = FIGURES / "cover.pdf"
COVER_PNG = FIGURES / "cover.png"
COVER_ASSETS = (COVER_SVG, COVER_PDF, COVER_PNG)
COVER_PROGRAM = ROOT / "scripts" / "manuscript_cover.py"
FIGURE_PROGRAM = ROOT / "scripts" / "manuscript_figures.py"
ANALYSIS_PROGRAM = ROOT / "scripts" / "manuscript_analysis.py"
FUNCTIONAL_PROGRAM = ROOT / "scripts" / "free_energy_example.py"
FORMALISM_FILTER = ROOT / "scripts" / "filters" / "formalism.lua"
GNN_BRIDGE = ROOT / "GNN" / "act_inf_ontology_terms.json"
FRONTMATTER_FILES = ("00a_vocabulary.md", "00b_network.md", "00c_reading_guide.md", "00d_gnn_bridge.md")
SECTION_FILES = [
    "00_abstract.md",
    "01_introduction.md",
    "02_related_work.md",
    "03_methods.md",
    "04_results.md",
    "05_discussion.md",
    "06_conclusion.md",
    "07_reproducibility.md",
    "99_references.md",
]
REQUIRED_SECTIONS = (
    "sec:abstract",
    "sec:introduction",
    "sec:related-work",
    "sec:methods",
    "sec:results",
    "sec:discussion",
    "sec:conclusion",
    "sec:reproducibility",
    "sec:references",
)
FRONTMATTER_LABELS = ("sec:vocabulary-portrait", "sec:term-network", "sec:reading-guide", "sec:gnn-bridge")
FORBIDDEN_HEADING_CODES = (
    (84, 79, 68, 79),
    (70, 73, 88, 77, 69),
    (80, 76, 65, 67, 69, 72, 79, 76, 68, 69, 82),
    (68, 114, 97, 102, 116),
    (83, 99, 114, 97, 116, 99, 104),
    (78, 111, 116, 101, 115),
)
FORBIDDEN_TERMS = (
    tuple((108, 101, 103, 97, 99, 121)),
    tuple((115, 116, 117, 98)),
    tuple((109, 111, 99, 107)),
    tuple((119, 111, 114, 107, 32, 105, 110, 32, 112, 114, 111, 103, 114, 101, 115, 115)),
)
HASH_PATTERN = re.compile(r"^[0-9a-f]{64}$")
VARIABLE_TOKEN = re.compile(r"\{\{([A-Z][A-Z0-9_]*)\}\}")
MANIFEST_SCHEMA = "active-inference-ontology/manuscript/v2"
RENDER_SCHEMA = "active-inference-ontology/render/v1"
FORMATS = ("pdf", "html", "docx", "epub")
PANDOC_CONTENT_FAILURE = re.compile(
    r"\[warning\].*(could not fetch resource|could not convert tex math|citeproc: citation .* not found)",
    re.IGNORECASE,
)


class ManuscriptError(Exception):
    """A user-correctable manuscript or rendering error."""


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_ontology_module() -> Any:
    spec = importlib.util.spec_from_file_location("ontology_cli", ROOT / "scripts" / "ontology.py")
    if not spec or not spec.loader:
        raise ManuscriptError("cannot load scripts/ontology.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_text(path: Path, content: str, *, check: bool = False) -> list[str]:
    if check:
        if not path.is_file():
            return [f"missing generated manuscript artifact: {path.relative_to(ROOT)}"]
        try:
            current = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return [f"generated manuscript artifact is not valid UTF-8: {path.relative_to(ROOT)}"]
        if current != content:
            return [f"generated manuscript artifact is stale: {path.relative_to(ROOT)}"]
        return []
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", delete=False
        ) as handle:
            handle.write(content)
            temporary = Path(handle.name)
        temporary.replace(path)
    finally:
        if temporary and temporary.exists():
            temporary.unlink()
    return []


def write_bytes(path: Path, content: bytes, *, check: bool = False) -> list[str]:
    if check:
        if not path.is_file():
            return [f"missing generated manuscript artifact: {path.relative_to(ROOT)}"]
        if path.read_bytes() != content:
            return [f"generated manuscript artifact is stale: {path.relative_to(ROOT)}"]
        return []
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile("wb", dir=path.parent, prefix=f".{path.name}.", delete=False) as handle:
            handle.write(content)
            temporary = Path(handle.name)
        temporary.replace(path)
    finally:
        if temporary and temporary.exists():
            temporary.unlink()
    return []


def load_yaml(path: Path) -> dict[str, Any]:
    try:
        import yaml
    except ImportError as exc:
        raise ManuscriptError("manuscript validation requires PyYAML; install requirements-manuscript.txt") from exc
    try:
        value = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ManuscriptError(f"invalid YAML {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ManuscriptError(f"YAML root must be an object: {path}")
    return value


def ontology_state(*, strict: bool = True) -> tuple[Any, dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
    ontology = load_ontology_module()
    config = ontology.load_config()
    source, paths, errors = ontology.load_and_validate(config, strict=strict)
    if errors:
        raise ManuscriptError("ontology validation failed:\n- " + "\n- ".join(errors))
    export = ontology.build_export(source, config, paths["source"])
    manifest = ontology.read_json(paths["manifest"])
    report = ontology.quality_report(source, config)
    return ontology, source, export, manifest, report


def flatten_variables(source: dict[str, Any], export: dict[str, Any], manifest: dict[str, Any], report: dict[str, Any]) -> dict[str, Any]:
    terms = source["terms"]
    list_counts = report["lists"]
    status_counts = report["statuses"]
    relation_counts = Counter(rel["type"] for term in terms for rel in term["relations"])
    tag_counts = Counter(term["tag"] for term in terms if term["tag"])
    coverage_by_list = {
        name: dict.fromkeys(("terms", "tag", "primaryDefinition", "correctExample", "incorrectExample", "connectionsText"), 0)
        for name in list_counts
    }
    for term in terms:
        coverage = coverage_by_list[term["list"]]
        coverage["terms"] += 1
        coverage["tag"] += bool(term["tag"])
        coverage["primaryDefinition"] += bool(term["definitions"]["primary"])
        coverage["correctExample"] += bool(term["examples"]["correct"])
        coverage["incorrectExample"] += bool(term["examples"]["incorrect"])
        coverage["connectionsText"] += bool(term["connectionsText"])
    labels = {term["id"]: term["term"] for term in terms}
    edges = {(term["id"], relation["target"]) for term in terms for relation in term["relations"]}
    sources = {left for left, _ in edges}
    targets = {right for _, right in edges}
    focus = "term-active-inference"
    incoming = {left for left, right in edges if right == focus}
    outgoing = {right for left, right in edges if left == focus}
    ontology = load_ontology_module()
    mention_mismatches = sum(
        {relation["target"] for relation in term["relations"] if relation["type"] == "mentions"} != {
            relation["target"]
            for relation in ontology.mention_relations(term["connectionsText"] or "", term["id"], terms)
        }
        for term in terms
    )
    bridge = json.loads(GNN_BRIDGE.read_text(encoding="utf-8"))
    analysis = load_local_program(ANALYSIS_PROGRAM)
    mixing = analysis.mention_mixing(source)
    current = next(item for item in manifest["releases"] if item["version"] == manifest["currentRelease"])
    return {
        "release": source["release"],
        "counts": {
            "terms": report["termCount"],
            "tags": report["tagCount"],
            "relations": report["relationCount"],
            "edges": export["counts"]["edges"],
        },
        "lists": dict(sorted(list_counts.items())),
        "coverageByList": coverage_by_list,
        "statuses": dict(sorted(status_counts.items())),
        "tags": dict(sorted(tag_counts.items())),
        "relations": dict(sorted(relation_counts.items())),
        "graph": {
            "sources": len(sources),
            "targets": len(targets),
            "incidentTerms": len(sources | targets),
            "isolatedTerms": len(terms) - len(sources | targets),
            "reciprocalPairs": sum(left < right and (right, left) in edges for left, right in edges),
            "incomingFocalLabels": sorted((labels[identifier] for identifier in incoming), key=str.casefold),
            "outgoingFocalLabels": sorted((labels[identifier] for identifier in outgoing), key=str.casefold),
            "focalNeighbors": len(incoming | outgoing),
            "mentionMismatches": mention_mismatches,
        },
        "functionalExample": load_local_program(FUNCTIONAL_PROGRAM).report()["functionals"],
        "gnn": bridge["counts"],
        "gnnMatches": {
            label: row["id"] for label, row in bridge["declared"].items() if row["status"] == "resolved"
        },
        "mixing": mixing,
        "analysis": analysis.analysis_variables(source, bridge, mixing=mixing),
        "missing": report["missing"],
        "source": export["source"],
        "currentRelease": {
            "version": current["version"],
            "date": current["date"],
            "label": current["label"],
            "artifacts": current["artifacts"],
            "validationSummary": current["validationSummary"],
        },
        "historicalReleases": [
            {
                "version": item["version"], "label": item["label"], "date": item["date"], "status": item["status"],
                "artifactCount": len(item["artifacts"]),
            }
            for item in manifest["releases"]
        ],
    }


def md(value: Any) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ").strip()


def table_profile(values: dict[str, Any]) -> str:
    rows = [
        ("Terms", values["counts"]["terms"]),
        ("Explicit relations", values["counts"]["relations"]),
        ("Distinct tags", values["counts"]["tags"]),
        ("Core terms", values["lists"]["Core"]),
        ("Entailed terms", values["lists"]["Entailed"]),
        ("Supplement terms", values["lists"]["Supplement"]),
        ("Published terms", values["statuses"]["published"]),
    ]
    body = "| Measure | Value |\n|---|---:|\n" + "\n".join(f"| {md(k)} | {md(v)} |" for k, v in rows)
    return body + "\n\n: Profile of the current ontology release. {#tbl:profile}\n"


def table_completeness(values: dict[str, Any]) -> str:
    total = values["counts"]["terms"]
    fields = [
        ("Tag", "tag"),
        ("Primary definition", "primaryDefinition"),
        ("Correct example", "correctExample"),
        ("Incorrect example", "incorrectExample"),
        ("Connection text", "connectionsText"),
    ]
    rows = []
    for label, key in fields:
        missing = values["missing"][key]
        present = total - missing
        rows.append(f"| {label} | {present} | {missing} | {present / total:.1%} |")
    return (
        "| Field | Present | Missing | Coverage |\n|---|---:|---:|---:|\n"
        + "\n".join(rows)
        + "\n\n: Field coverage in the source record model. {#tbl:completeness}\n"
    )


def table_coverage_by_list(values: dict[str, Any]) -> str:
    keys = ("terms", "tag", "primaryDefinition", "correctExample", "incorrectExample", "connectionsText")
    rows = ["| List | Terms | Tag | Primary def. | Correct ex. | Incorrect ex. | Connection text |"]
    rows.append("|---|---:|---:|---:|---:|---:|---:|")
    for name, coverage in values["coverageByList"].items():
        counts = " | ".join(str(coverage[key]) for key in keys)
        rows.append(f"| {md(name)} | {counts} |")
    return "\n".join(rows) + "\n\n: Populated fields by curation list. {#tbl:coverage-by-list}\n"


def table_relation_mixing(values: dict[str, Any]) -> str:
    mixing = values["mixing"]
    lists = mixing["lists"]
    header = "| Source list | " + " | ".join(md(name) for name in lists) + " | Outgoing |"
    divider = "|---|" + "---:|" * (len(lists) + 1)
    rows = [header, divider]
    for name in lists:
        counts = " | ".join(str(mixing["counts"][name][target]) for target in lists)
        rows.append(f"| {md(name)} | {counts} | {mixing['outgoing'][name]} |")
    incoming = " | ".join(str(mixing["incoming"][name]) for name in lists)
    rows.append(f"| Incoming | {incoming} | {sum(mixing['incoming'].values())} |")
    return "\n".join(rows) + "\n\n: Directed mention counts by source and target curation list. {#tbl:relation-mixing}\n"


def table_relations(values: dict[str, Any]) -> str:
    rows = "\n".join(f"| {md(key)} | {value} |" for key, value in values["relations"].items())
    return "| Relation type | Edges |\n|---|---:|\n" + rows + "\n\n: Explicit relation types in the current graph. {#tbl:relations}\n"


def table_releases(values: dict[str, Any]) -> str:
    rows = "\n".join(
        f"| {md(item['version'])} | {md(item['label'])} | {md(item['date'] or 'not recorded')} | {md(item['status'])} |"
        for item in values["historicalReleases"]
    )
    return "| Release | Label | Date | State |\n|---|---|---|---|\n" + rows + "\n\n: Release lineage recorded by the manifest. {#tbl:releases}\n"


def table_artifacts(values: dict[str, Any]) -> str:
    rows = "\n".join(
        f"| {md(item['kind'])} | `{md(item['path'])}` | `{item['sha256'][:12]}…` |"
        for item in values["currentRelease"]["artifacts"]
    )
    return "| Kind | Path | SHA-256 prefix |\n|---|---|---|\n" + rows + "\n\n: Current-release artifact closure. {#tbl:artifacts}\n"


@lru_cache(maxsize=None)
def load_local_program(path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(f"ontology_{path.stem}", path)
    if not spec or not spec.loader:
        raise ManuscriptError(f"cannot load manuscript program: {path.name}")
    program = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(program)
    except ImportError as exc:
        raise ManuscriptError(f"{path.name} has an unavailable dependency; install requirements-manuscript.txt") from exc
    return program


def figure_bytes(name: str, values: dict[str, Any], source: dict[str, Any]) -> bytes:
    try:
        return load_local_program(FIGURE_PROGRAM).figure_bytes(name, values, source)
    except ImportError as exc:
        raise ManuscriptError("figure generation requires matplotlib; install requirements-manuscript.txt") from exc


FIGURE_SPECS: tuple[tuple[str, str, str], ...] = (
    ("vocabulary_portrait", "fig:vocabulary-portrait", FRONTMATTER_FILES[0]),
    ("term_network", "fig:term-network", FRONTMATTER_FILES[1]),
    ("reading_guide", "fig:reading-guide", FRONTMATTER_FILES[2]),
    ("gnn_bridge", "fig:gnn-bridge", FRONTMATTER_FILES[3]),
    ("pipeline_provenance", "fig:pipeline", "03_methods.md"),
    ("term_composition", "fig:composition", "04_results.md"),
    ("relation_structure", "fig:relations", "04_results.md"),
    ("metadata_completeness", "fig:metadata", "04_results.md"),
    ("release_history", "fig:release", "04_results.md"),
    ("validation_integrity", "fig:validation", "07_reproducibility.md"),
)


def figure_input_sha256(name: str, values: dict[str, Any]) -> str:
    payload = canonical_json({"figure": name, "program": sha256(FIGURE_PROGRAM), "values": values}).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def figure_registry(values: dict[str, Any], sections: dict[str, str]) -> list[dict[str, Any]]:
    registry = []
    for name, label, section in FIGURE_SPECS:
        figure = re.compile(
            rf'^!\[([^\]\n]+)\]\(\.\./figures/{name}\.png\)\{{#{re.escape(label)} ([^\n]+)\}}$',
            re.MULTILINE,
        )
        matches = figure.findall(sections[section])
        if len(matches) != 1:
            raise ManuscriptError(f"{section} must declare one {label} figure for {name}.png")
        caption, attributes = matches[0]
        width = re.search(r"(?:^| )width=([1-9][0-9]?|100)%(?: |$)", attributes)
        alternative = re.search(r'(?:^| )alt="([^"]+)"(?: |$)', attributes)
        if not width or not alternative or not alternative[1].strip() or alternative[1].strip() == caption:
            raise ManuscriptError(f"{section} {label} requires a width and alternative text distinct from its caption")
        registry.append({
            "figure_id": name,
            "filename": f"{name}.png",
            "caption": caption,
            "label": label,
            "section": section,
            "width": f"{int(width[1]) / 100:.2f}",
            "metadata": {"alt_text": alternative[1]},
            "generated_by": "scripts/manuscript_figures.py:figure_bytes",
            "input_sha256": figure_input_sha256(name, values),
        })
    return registry


def pandoc_metadata(config: dict[str, Any]) -> dict[str, Any]:
    paper = config.get("paper")
    authors = config.get("authors")
    metadata = config.get("metadata")
    render = config.get("render")
    if not isinstance(paper, dict) or not isinstance(paper.get("title"), str) or not paper["title"].strip():
        raise ManuscriptError("manuscript config requires paper.title")
    if not isinstance(authors, list) or not authors or any(
        not isinstance(author, dict) or not isinstance(author.get("name"), str) or not author["name"].strip()
        for author in authors
    ):
        raise ManuscriptError("manuscript config requires an authors list with a name for each author")
    if not isinstance(metadata, dict) or not isinstance(metadata.get("language"), str) or not metadata["language"].strip():
        raise ManuscriptError("manuscript config requires metadata.language")
    formats = render.get("formats") if isinstance(render, dict) else None
    if not isinstance(formats, dict) or any(formats.get(fmt) is not True for fmt in FORMATS):
        raise ManuscriptError("manuscript config must enable PDF, HTML, DOCX, and EPUB under render.formats")
    result = {key: paper[key] for key in ("title", "subtitle", "description", "date") if key in paper}
    if isinstance(result.get("date"), date):
        result["date"] = result["date"].isoformat()
    result.update(author=[author["name"] for author in authors], lang=metadata["language"])
    affiliations = [author["affiliation"] for author in authors if "affiliation" in author]
    if any(not isinstance(value, str) or not value.strip() for value in affiliations):
        raise ManuscriptError("each author affiliation must be a nonempty string")
    result["affiliation"] = list(dict.fromkeys(affiliations))
    for key in ("geometry", "documentclass", "fontsize"):
        if key in metadata:
            result[key] = metadata[key]
    if "keywords" in config:
        result["keywords"] = config["keywords"]
    result.update({"link-citations": True, "linkReferences": True, "colorlinks": True})
    return result


def parse_edition_date(value: Any) -> date:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ManuscriptError("manuscript date must use YYYY-MM-DD")
    try:
        day = date.fromisoformat(value)
    except ValueError as exc:
        raise ManuscriptError(f"invalid manuscript date: {value}") from exc
    if not 1980 <= day.year <= 2107:
        raise ManuscriptError("the manuscript date must be in the ZIP date range 1980–2107")
    return day


def read_edition() -> dict[str, str]:
    try:
        stored = json.loads(EDITION_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ManuscriptError(f"cannot read the stored manuscript edition: {exc}") from exc
    if not isinstance(stored, dict) or set(stored) != {"date", "timezone"} or not isinstance(stored["timezone"], str):
        raise ManuscriptError("stored manuscript edition requires a date and timezone")
    parse_edition_date(stored["date"])
    return stored


def select_edition(config: dict[str, Any], *, check: bool, edition_date: str | None) -> dict[str, str]:
    policy = config.get("publication")
    timezone = policy.get("timezone") if isinstance(policy, dict) else None
    if not isinstance(timezone, str) or not timezone:
        raise ManuscriptError("manuscript config requires publication.timezone")
    try:
        zone = ZoneInfo(timezone)
    except (ValueError, ZoneInfoNotFoundError) as exc:
        raise ManuscriptError(f"invalid publication.timezone: {timezone}") from exc
    if edition_date is not None:
        day = parse_edition_date(edition_date)
    elif check:
        day = parse_edition_date(read_edition()["date"])
    else:
        day = datetime.now(zone).date()
    return {"date": day.isoformat(), "timezone": timezone}


def latex_preamble() -> str:
    text = (MANUSCRIPT / "preamble.md").read_text(encoding="utf-8")
    blocks = re.findall(r"^```latex[ \t]*\n(.*?)^```[ \t]*$", text, flags=re.MULTILINE | re.DOTALL)
    if len(blocks) != 1 or not blocks[0].strip():
        raise ManuscriptError("preamble.md requires one nonempty fenced latex block")
    return blocks[0].rstrip() + "\n" + r"""\usepackage{float}
\newsavebox{\ontologypagebox}
\renewcommand{\maketitle}{}
"""


def cover_alternative(config: dict[str, Any]) -> str:
    paper = config["paper"]
    cover = paper.get("cover")
    if not isinstance(cover, dict) or cover.get("image") != f"assets/{COVER_PNG.name}":
        raise ManuscriptError("paper.cover.image must name assets/cover.png for Template staging")
    alternative = cover.get("alt")
    if not isinstance(alternative, str) or not alternative.strip():
        raise ManuscriptError("paper.cover.alt must describe the cover illustration")
    frontmatter = paper.get("frontmatter")
    if frontmatter != list(FRONTMATTER_FILES):
        raise ManuscriptError("paper.frontmatter must list the four authored visual plates in reading order")
    return alternative.strip()


def latex_text(value: object) -> str:
    escapes = {"\\": r"\textbackslash{}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    escapes.update({letter: "\\" + letter for letter in "&%$#_{}"})
    return "".join(escapes.get(letter, letter) for letter in str(value))


def pdf_reader_source(sections: dict[str, str], metadata: dict[str, Any], values: dict[str, Any]) -> str:
    title = latex_text(metadata["title"])
    subtitle = latex_text(metadata.get("subtitle", ""))
    author = latex_text(", ".join(metadata["author"]))
    institution = latex_text(", ".join(metadata.get("affiliation", [])))
    publication_date = latex_text(metadata.get("date", ""))
    release = latex_text(values["release"]["version"])
    cover = COVER_PDF.relative_to(ROOT).as_posix()
    chunks = [rf"""
```{{=latex}}
\begin{{titlepage}}
\thispagestyle{{empty}}
\centering
\vspace*{{0.20in}}
{{\sffamily\bfseries\fontsize{{13}}{{17}}\selectfont\color[HTML]{{B41218}} {author}\par}}
{{\sffamily\fontsize{{11}}{{14}}\selectfont\color[HTML]{{343434}} {institution}\par}}
\vspace{{0.09in}}
{{\bfseries\fontsize{{32}}{{39}}\selectfont\color[HTML]{{111111}} {title}\par}}
\vspace{{0.13in}}
{{\sffamily\fontsize{{17}}{{22}}\selectfont\color[HTML]{{343434}} {subtitle}\par}}
\vfill
\includegraphics[width=\linewidth,height=0.64\textheight,keepaspectratio]{{{cover}}}
\vfill
{{\sffamily\bfseries\large Vocabulary \quad / \quad Directed graph \quad / \quad Model semantics\par}}
\vspace{{0.05in}}
{{\sffamily\color[HTML]{{343434}} Content release {release}\quad\textbullet\quad Manuscript date {publication_date}\par}}
\end{{titlepage}}
\setcounter{{page}}{{2}}
```
""".strip()]
    for name in FRONTMATTER_FILES:
        plate = re.sub(r"(?<= )width=[0-9]+% ", "", sections[name], count=1)
        chunks.extend([r"""
```{=latex}
\clearpage
\thispagestyle{empty}
\begin{lrbox}{\ontologypagebox}
\begin{minipage}{\textwidth}
\floatplacement{figure}{H}
\setkeys{Gin}{width=\linewidth,height=0.76\textheight,keepaspectratio}
```
""".strip(), plate.rstrip(), r"""
```{=latex}
\end{minipage}
\end{lrbox}
\ifdim\dimexpr\ht\ontologypagebox+\dp\ontologypagebox\relax>\textheight
  \PackageError{ontology}{Visual frontmatter exceeds one page}{Shorten the plate heading or caption.}
\fi
\noindent\usebox{\ontologypagebox}
\clearpage
```
""".strip()])
    chunks.append(r"""
```{=latex}
\tableofcontents
\clearpage
```
""".strip())
    chunks.extend(sections[name].rstrip() for name in SECTION_FILES)
    return "\n\n".join(chunks) + "\n"


def variables_for_source(values: dict[str, Any], edition: dict[str, str]) -> dict[str, Any]:
    variables = dict(values)
    variables.update(values["analysis"])
    variables.update({
        "TERM_COUNT": values["counts"]["terms"],
        "RELATION_COUNT": values["counts"]["relations"],
        "TAG_COUNT": values["counts"]["tags"],
        "TAGGED_TERM_COUNT": values["counts"]["terms"] - values["missing"]["tag"],
        "RELEASE_VERSION": values["release"]["version"],
        "RELEASE_LABEL": values["release"]["label"],
        "RELEASE_DATE": values["release"]["date"],
        "MANUSCRIPT_DATE": edition["date"],
        "SOURCE_SHA256": values["source"]["sha256"],
        "LIST_COUNTS": ", ".join(f"{key}={value}" for key, value in values["lists"].items()),
        "STATUS_COUNTS": ", ".join(f"{key}={value}" for key, value in values["statuses"].items() if value),
        "RELATION_COUNTS": ", ".join(f"{key}={value}" for key, value in values["relations"].items()),
        "GRAPH_SOURCE_COUNT": values["graph"]["sources"],
        "GRAPH_TARGET_COUNT": values["graph"]["targets"],
        "GRAPH_TERM_COUNT": values["graph"]["incidentTerms"],
        "GRAPH_ISOLATED_COUNT": values["graph"]["isolatedTerms"],
        "GRAPH_RECIPROCAL_PAIR_COUNT": values["graph"]["reciprocalPairs"],
        "CONNECTION_TEXT_COUNT": values["counts"]["terms"] - values["missing"]["connectionsText"],
        "EGO_INCOMING_COUNT": len(values["graph"]["incomingFocalLabels"]),
        "EGO_OUTGOING_COUNT": len(values["graph"]["outgoingFocalLabels"]),
        "EGO_EDGE_COUNT": len(values["graph"]["incomingFocalLabels"]) + len(values["graph"]["outgoingFocalLabels"]),
        "EGO_NEIGHBOR_COUNT": values["graph"]["focalNeighbors"],
        "EGO_INCOMING_LABELS": ", ".join(values["graph"]["incomingFocalLabels"]),
        "EGO_OUTGOING_LABELS": ", ".join(values["graph"]["outgoingFocalLabels"]),
        "MENTION_MISMATCH_COUNT": values["graph"]["mentionMismatches"],
        **{f"{key}_NATS": f"{entry['nats']:.6f}" for key, entry in values["functionalExample"].items()},
        "GNN_DECLARED_COUNT": values["gnn"]["declaredLabels"],
        "GNN_RESOLVED_COUNT": values["gnn"]["resolvedDeclaredLabels"],
        "GNN_UNRESOLVED_COUNT": values["gnn"]["unresolvedDeclaredLabels"],
        "CURRENT_ARTIFACT_COUNT": len(values["currentRelease"]["artifacts"]),
        "HISTORICAL_RELEASE_COUNT": sum(item["status"] == "archived" for item in values["historicalReleases"]),
        "ARCHIVED_ARTIFACT_COUNT": sum(
            item["artifactCount"] for item in values["historicalReleases"] if item["status"] == "archived"
        ),
        "MISSING_TAG": values["missing"]["tag"],
        "MISSING_PRIMARY_DEFINITION": values["missing"]["primaryDefinition"],
        "MISSING_CORRECT_EXAMPLE": values["missing"]["correctExample"],
        "MISSING_INCORRECT_EXAMPLE": values["missing"]["incorrectExample"],
        "MISSING_CONNECTIONS": values["missing"]["connectionsText"],
        "TABLE_PROFILE": table_profile(values),
        "TABLE_COMPLETENESS": table_completeness(values),
        "TABLE_COVERAGE_BY_LIST": table_coverage_by_list(values),
        "TABLE_RELATION_MIXING": table_relation_mixing(values),
        "TABLE_RELATIONS": table_relations(values),
        "TABLE_RELEASES": table_releases(values),
        "TABLE_ARTIFACTS": table_artifacts(values),
        "FIGURE_ROOT": "../figures",
    })
    return variables


def replace_tokens(text: str, variables: dict[str, Any]) -> str:
    def replace(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in variables:
            raise ManuscriptError(f"unresolved manuscript variable: {{{{{key}}}}}")
        return str(variables[key])

    resolved = VARIABLE_TOKEN.sub(replace, text)
    # Resolved sections sit one level below the generated figure directory.
    return resolved.replace("](output/figures/", "](../figures/")


def generated_files() -> list[Path]:
    return [
        VARIABLES_PATH, REGISTRY_PATH, PANDOC_METADATA, PANDOC_PREAMBLE, RESOLVED / "combined.md",
        PANDOC_PDF_SOURCE, PANDOC_HTML_COVER, PANDOC_DOCX_COVER, EDITION_PATH, NATIVE_CONFIG,
        *COVER_ASSETS,
        *(RESOLVED / name for name in (*FRONTMATTER_FILES, *SECTION_FILES)),
        *(FIGURES / f"{name}.png" for name, *_ in FIGURE_SPECS),
    ]


def generate(*, check: bool = False, edition_date: str | None = None) -> list[str]:
    _, source, export, manifest, report = ontology_state(strict=True)
    config = load_yaml(MANUSCRIPT / "config.yaml")
    edition = select_edition(config, check=check, edition_date=edition_date)
    values = flatten_variables(source, export, manifest, report)
    variables = variables_for_source(values, edition)
    errors: list[str] = []
    resolved_sections: dict[str, str] = {}
    for name in (*FRONTMATTER_FILES, *SECTION_FILES):
        source_path = MANUSCRIPT / name
        if not source_path.is_file():
            errors.append(f"missing manuscript source section: {source_path.relative_to(ROOT)}")
            continue
        resolved = replace_tokens(source_path.read_text(encoding="utf-8"), variables)
        resolved_sections[name] = resolved.rstrip() + "\n"
    if errors:
        return errors

    registry = figure_registry(values, resolved_sections)
    metadata = pandoc_metadata(config)
    metadata["date"] = edition["date"]
    native_config = dict(config, paper={**config["paper"], "date": edition["date"]})
    alternative = cover_alternative(config)
    preamble = latex_preamble()
    pdf = pdf_reader_source(resolved_sections, metadata, values)
    cover = COVER_SVG.relative_to(ROOT).as_posix()
    cover_html = (
        '<style>html,body { color-scheme:light; color:#111; background:white; } '
        'a:any-link { color:#a31319; text-underline-offset:.13em; } '
        'h1,h2,h3 { color:#111; } h1 { border-top:2px solid #b41218; padding-top:.4em; } '
        'math[display="block"] { display: block math; max-inline-size: 100%; overflow-x: auto; }</style>\n'
        '<div class="edition-cover" style="margin:2em auto;max-width:42em;">'
        f'<img src="{cover}" alt="{html.escape(alternative, quote=True)}" style="display:block;max-width:100%;height:auto;">'
        "</div>\n"
    )
    cover_docx = f'![{alternative}](../figures/{COVER_PNG.name}){{width=94%}}\n'
    affiliation = ", ".join(metadata["affiliation"])
    combined = "\n\n".join(resolved_sections.values()).rstrip() + "\n"
    if affiliation:
        combined = f"*Affiliation* {affiliation}\n\n" + combined
    text_outputs = {
        EDITION_PATH: canonical_json(edition),
        NATIVE_CONFIG: "# Project-resolved config\n" + canonical_json(native_config),
        VARIABLES_PATH: canonical_json(variables),
        REGISTRY_PATH: canonical_json(registry),
        PANDOC_METADATA: canonical_json(metadata),
        PANDOC_PREAMBLE: preamble,
        PANDOC_PDF_SOURCE: pdf,
        PANDOC_HTML_COVER: cover_html,
        PANDOC_DOCX_COVER: cover_docx,
        RESOLVED / "combined.md": combined,
        **{RESOLVED / name: resolved for name, resolved in resolved_sections.items()},
    }
    # Finish every visual before replacing the edition or any resolved inputs.
    visual_outputs: dict[Path, bytes] = {}
    portable = check and os.environ.get("MANUSCRIPT_PORTABLE_CHECK") == "1"
    for target in COVER_ASSETS:
        if check and not target.is_file():
            errors.append(f"generated cover is missing: {target.relative_to(ROOT)}")
        elif not portable:
            visual_outputs[target] = load_local_program(COVER_PROGRAM).cover_bytes(source, target.suffix[1:])
    for name, *_ in FIGURE_SPECS:
        target = FIGURES / f"{name}.png"
        if check and not target.is_file():
            errors.append(f"generated figure is missing: {target.relative_to(ROOT)}")
        elif not portable:
            visual_outputs[target] = figure_bytes(name, values, source)
    for target, content in text_outputs.items():
        errors.extend(write_text(target, content, check=check))
    for target, content in visual_outputs.items():
        errors.extend(write_bytes(target, content, check=check))
    return errors


def heading_records(text: str) -> list[tuple[int, str, str]]:
    records = []
    for line in text.splitlines():
        match = re.match(r"^(#+)\s+(.+?)(?:\s+\{#([^}\s]+)[^}]*\})?\s*$", line)
        if match:
            records.append((len(match[1]), match[2].strip(), match[3] or ""))
    return records


def parse_bib(path: Path) -> dict[str, dict[str, str]]:
    text = path.read_text(encoding="utf-8")
    entries: dict[str, dict[str, str]] = {}
    for match in re.finditer(r"@(\w+)\s*\{\s*([^,]+),(.+?)\n\}", text, re.DOTALL):
        entry_type, key, body = match.group(1).lower(), match.group(2).strip(), match.group(3)
        fields = {"type": entry_type}
        for field, value in re.findall(r"^\s*([A-Za-z][A-Za-z0-9_]*)\s*=\s*\{(.*?)\}\s*,?\s*$", body, re.MULTILINE):
            fields[field.lower()] = value.strip()
        if key in entries:
            raise ManuscriptError(f"duplicate bibliography key: {key}")
        entries[key] = fields
    if not entries:
        raise ManuscriptError("references.bib contains no entries")
    return entries


def validate_bibliography() -> list[str]:
    entries = parse_bib(MANUSCRIPT / "references.bib")
    errors: list[str] = []
    required = ("author", "title", "year")
    for key, entry in entries.items():
        for field in required:
            if not entry.get(field):
                errors.append(f"reference {key} is missing {field}")
        if entry.get("year") and not re.fullmatch(r"[12][0-9]{3}", entry["year"]):
            errors.append(f"reference {key} has invalid year")
        if entry.get("doi") and not re.match(r"^10\.\d{4,}/\S+", entry["doi"]):
            errors.append(f"reference {key} has invalid DOI")
        if entry.get("url") and not re.match(r"^https?://", entry["url"]):
            errors.append(f"reference {key} has invalid URL")
        kind = entry["type"]
        constraints = {
            "article": ("journal", "volume", "pages"),
            "inproceedings": ("booktitle", "pages"),
            "book": ("publisher",),
            "preprint": ("repository", "identifier"),
            "dataset": ("url",),
            "software": ("url", "version"),
        }
        for field in constraints.get(kind, ()):
            if not entry.get(field):
                errors.append(f"reference {key} ({kind}) is missing {field}")
    return errors


def validate_document_structure() -> list[str]:
    errors: list[str] = []
    names = (*FRONTMATTER_FILES, *SECTION_FILES)
    labels = (*FRONTMATTER_LABELS, *REQUIRED_SECTIONS)
    if any(not (MANUSCRIPT / name).is_file() for name in names):
        return ["manuscript source sections are incomplete"]
    resolved = (RESOLVED / "combined.md").read_text(encoding="utf-8") if (RESOLVED / "combined.md").is_file() else ""
    records = heading_records(resolved)
    h1 = [label for level, _, label in records if level == 1]
    if tuple(h1) != labels:
        errors.append(f"main section order is invalid: {h1!r}")
    for name, expected in zip(names, labels, strict=True):
        headings = heading_records((MANUSCRIPT / name).read_text(encoding="utf-8"))
        top = [label for level, _, label in headings if level == 1]
        if top != [expected]:
            errors.append(f"{name} must contain one H1 labeled {expected}")
    if any(level > 3 for level, _, _ in records):
        errors.append("heading depth exceeds H3")
    forbidden = {"".join(chr(value) for value in code) for code in FORBIDDEN_HEADING_CODES}
    if any(title in forbidden for _, title, _ in records):
        errors.append("forbidden manuscript heading present")
    abstract = (RESOLVED / SECTION_FILES[0]).read_text(encoding="utf-8")
    if len(re.findall(r"\b[\w'-]+\b", abstract)) > 300:
        errors.append("abstract exceeds 300 words")
    if VARIABLE_TOKEN.search(resolved):
        errors.append("resolved manuscript contains unresolved variables")
    return errors


def validate_references_and_labels() -> list[str]:
    errors = validate_bibliography()
    try:
        text = (RESOLVED / "combined.md").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return errors + [f"cannot read resolved manuscript: {exc}"]
    label_counts = Counter(re.findall(r"\{#((?:fig|eq|tbl|sec):[A-Za-z0-9_-]+)(?:\s+[^}]*)?\}", text))
    label_counts.update(re.findall(r"^:{3,}\s*\{[^}\n]*#((?:def|prop|thm):[A-Za-z0-9_-]+)", text, flags=re.MULTILINE))
    labels = set(label_counts)
    formalism_prefixes = ("fig:", "eq:", "tbl:", "sec:", "def:", "prop:", "thm:")
    citation_keys = set(re.findall(r"(?<![A-Za-z])@([A-Za-z][A-Za-z0-9_:-]*)", text))
    refs = {key for key in citation_keys if key.startswith(formalism_prefixes)}
    for label in sorted(label for label, count in label_counts.items() if count > 1):
        errors.append(f"duplicate manuscript label: {label}")
    for reference in sorted(refs - labels):
        errors.append(f"unresolved formalism reference: {reference}")
    for label in sorted(labels - refs):
        if not label.startswith("sec:"):
            errors.append(f"numbered manuscript item has no prose reference: {label}")
    try:
        registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return errors + [f"invalid figure registry: {exc}"]
    if not isinstance(registry, list):
        return errors + ["figure registry root must be an array"]
    expected_ids = {name for name, *_ in FIGURE_SPECS}
    registry_ids: set[str] = set()
    registry_filenames: set[str] = set()
    registry_labels: set[str] = set()
    for index, entry in enumerate(registry, start=1):
        if not isinstance(entry, dict):
            errors.append(f"figure registry entry {index} must be an object")
            continue
        for field in ("figure_id", "filename", "caption", "label", "section", "input_sha256"):
            if not isinstance(entry.get(field), str) or not entry[field].strip():
                errors.append(f"figure registry entry {index} is missing {field}")
        figure_id = entry.get("figure_id")
        filename = entry.get("filename")
        label = entry.get("label")
        input_hash = entry.get("input_sha256")
        metadata = entry.get("metadata")
        alternative = metadata.get("alt_text") if isinstance(metadata, dict) else None
        if not isinstance(alternative, str) or not alternative.strip() or alternative.strip() == entry.get("caption"):
            errors.append(f"figure registry requires distinct alternative text: {figure_id}")
        if isinstance(figure_id, str):
            if figure_id in registry_ids:
                errors.append(f"duplicate figure registry id: {figure_id}")
            registry_ids.add(figure_id)
        if isinstance(filename, str):
            if "/" in filename or "\\" in filename or ".." in PurePosixPath(filename).parts:
                errors.append(f"unsafe figure registry filename: {filename}")
            if filename in registry_filenames:
                errors.append(f"duplicate figure registry filename: {filename}")
            registry_filenames.add(filename)
        if isinstance(label, str):
            registry_labels.add(label)
        if isinstance(input_hash, str) and not HASH_PATTERN.fullmatch(input_hash):
            errors.append(f"invalid figure registry input hash: {figure_id}")
    if registry_ids != expected_ids:
        errors.append("figure registry does not enumerate the configured figures exactly")
    for label in sorted(label for label in registry_labels if label not in labels):
        errors.append(f"figure registry label is absent from manuscript: {label}")
    for entry in registry:
        if not isinstance(entry, dict) or not isinstance(entry.get("filename"), str):
            continue
        path = FIGURES / entry["filename"]
        if not path.is_file():
            errors.append(f"missing registered figure: {path.relative_to(ROOT)}")
    bib = parse_bib(MANUSCRIPT / "references.bib")
    for key in sorted(citation_keys - refs - set(bib)):
        errors.append(f"citation has no bibliography entry: {key}")
    return errors


def validate_claim_ledger() -> list[str]:
    ledger = load_yaml(DATA / "claim_ledger.yaml")
    claims = ledger.get("claims")
    if not isinstance(claims, list) or not claims:
        return ["claim ledger must contain a non-empty claims array"]
    bibliography = parse_bib(MANUSCRIPT / "references.bib")
    errors: list[str] = []
    identifiers: set[str] = set()
    for index, claim in enumerate(claims, start=1):
        prefix = f"claim ledger entry {index}"
        if not isinstance(claim, dict):
            errors.append(f"{prefix} must be an object")
            continue
        for field in ("id", "claim"):
            if not isinstance(claim.get(field), str) or not claim[field].strip():
                errors.append(f"{prefix}.{field} must be a non-empty string")
        identifier = claim.get("id")
        if isinstance(identifier, str):
            if identifier in identifiers:
                errors.append(f"duplicate claim id: {identifier}")
            identifiers.add(identifier)
        for field in ("evidence", "citations"):
            values = claim.get(field)
            if not isinstance(values, list) or not values:
                errors.append(f"{prefix}.{field} must be a non-empty array")
                continue
            for value in values:
                if not isinstance(value, str) or not value.strip():
                    errors.append(f"{prefix}.{field} members must be non-empty strings")
                elif field == "citations":
                    if value not in bibliography:
                        errors.append(f"{prefix} cites unknown reference {value}")
                else:
                    path, error = _manifest_path(value, f"{prefix}.evidence")
                    if error:
                        errors.append(error)
                    elif path is not None and not path.is_file():
                        errors.append(f"claim ledger evidence path is missing: {value}")
    return errors


def validate_images() -> list[str]:
    try:
        text = (RESOLVED / "combined.md").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [f"cannot read resolved manuscript images: {exc}"]
    errors = []
    registered = {f"{name}.png" for name, *_ in FIGURE_SPECS}
    for path in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", text):
        target = (RESOLVED / path).resolve()
        try:
            relative = target.relative_to(FIGURES.resolve()).as_posix()
        except ValueError:
            errors.append(f"manuscript image escapes figure directory: {path}")
            continue
        if relative not in registered:
            errors.append(f"manuscript image is not registered: {path}")
        if not target.is_file():
            errors.append(f"missing manuscript image: {path}")
        elif target.stat().st_size < 100:
            errors.append(f"manuscript image is unexpectedly small: {path}")
    return errors


def lexical_hygiene() -> list[str]:
    terms = ["".join(chr(value) for value in values) for values in FORBIDDEN_TERMS]
    errors = []
    suffixes = {".md", ".py", ".yaml", ".yml", ".toml", ".json", ".bib", ".txt", ".html"}
    local_environment = {
        ".git",
        ".venv",
        "venv",
        "__pycache__",
        ".ruff_cache",
        ".mypy_cache",
        ".pytest_cache",
        "node_modules",
        "Archived versions",
    }
    # The standard Python patch helper is an intentional test dependency.
    patch_import = "from unittest.mo" "ck import patch"
    for directory, subdirectories, filenames in os.walk(ROOT):
        subdirectories[:] = [name for name in subdirectories if name not in local_environment]
        for filename in filenames:
            path = Path(directory) / filename
            if path.suffix.lower() not in suffixes or path.is_symlink() or not path.is_file():
                continue
            relative = path.relative_to(ROOT)
            try:
                text = path.read_text(encoding="utf-8").casefold()
            except UnicodeDecodeError:
                continue
            if path.suffix.lower() == ".html":
                # Embedded images and fonts contain encoded binary bytes.
                text = re.sub(r"data:[\w.+-]+/[\w.+-]+;base64,[a-z0-9+/=]+", "", text)
            if relative.parts[0] == "tests" and path.suffix == ".py":
                text = "\n".join(line for line in text.splitlines() if line.strip() != patch_import)
            if any(term in text for term in terms):
                errors.append(f"active lexical hygiene violation in {relative}")
    return sorted(set(errors))


def publication_path(fmt: str) -> Path:
    if fmt not in FORMATS:
        raise ManuscriptError(f"unsupported manuscript format: {fmt}")
    return OUTPUT / fmt / f"active_inference_ontology.{fmt}"


def render_receipt_path(fmt: str) -> Path:
    path = publication_path(fmt)
    return path.with_name(path.name + ".render.json")


def read_render_receipt(fmt: str) -> dict[str, Any] | None:
    receipt = render_receipt_path(fmt)
    path, error = _manifest_path(receipt.relative_to(ROOT).as_posix(), f"{fmt} render receipt")
    if error:
        raise ManuscriptError(error)
    assert path is not None
    if not path.is_file():
        return None
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        raise ManuscriptError(f"cannot read {fmt} render receipt: {exc}") from exc
    if not isinstance(record, dict):
        raise ManuscriptError(f"{fmt} render receipt must be an object")
    return record


def render_input_paths() -> list[Path]:
    paths = [
        ROOT / name for name in (
            "ontology.source.json", "ontology.json", "ontology.toml", "releases.json",
            "schemas/source-v2.json", "schemas/export-v2.json", "schemas/manifest-v2.json",
            "scripts/ontology.py", "scripts/manuscript.py",
            "requirements-ci.txt", "requirements-manuscript.txt",
            ".github/gnn-pin.json", "GNN/declared-labels.json", "GNN/act_inf_ontology_terms.json",
        )
    ]
    paths.extend(MANUSCRIPT / name for name in (
        *FRONTMATTER_FILES, *SECTION_FILES, "config.yaml", "preamble.md", "references.bib", "data/claim_ledger.yaml",
    ))
    paths.extend((COVER_PROGRAM, FIGURE_PROGRAM, ANALYSIS_PROGRAM, FUNCTIONAL_PROGRAM, FORMALISM_FILTER))
    paths.extend(generated_files())
    return sorted(set(paths))


def render_input_records() -> list[dict[str, str]]:
    records = []
    for path in render_input_paths():
        if not path.resolve().is_relative_to(ROOT.resolve()):
            raise ManuscriptError(f"render input escapes repository: {path.relative_to(ROOT)}")
        if not path.is_file():
            raise ManuscriptError(f"missing render input: {path.relative_to(ROOT)}")
        records.append({"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path)})
    return records


def render_inputs_sha256(records: list[dict[str, str]]) -> str:
    """Bind a handoff to every source path and generated input byte."""
    return hashlib.sha256(canonical_json(records).encode("utf-8")).hexdigest()


def render_environment() -> dict[str, str]:
    day = parse_edition_date(read_edition()["date"])
    epoch = int(datetime(day.year, day.month, day.day, tzinfo=UTC).timestamp())
    return {"SOURCE_DATE_EPOCH": str(epoch), "TZ": "UTC"}


def render_command(fmt: str, target: Path, tools: dict[str, str]) -> list[str]:
    source = PANDOC_PDF_SOURCE if fmt == "pdf" else RESOLVED / "combined.md"
    inputs = [source.relative_to(ROOT).as_posix()]
    if fmt == "docx":
        inputs.insert(0, PANDOC_DOCX_COVER.relative_to(ROOT).as_posix())
    command = [
        tools["pandoc"], *inputs,
        "--from=markdown+tex_math_dollars+raw_tex+header_attributes",
        "--standalone", "--toc-depth=3", "--number-sections",
        "--metadata-file", PANDOC_METADATA.relative_to(ROOT).as_posix(),
        "--bibliography", (MANUSCRIPT / "references.bib").relative_to(ROOT).as_posix(),
        "--lua-filter", FORMALISM_FILTER.relative_to(ROOT).as_posix(),
        "--filter", tools["pandoc-crossref"], "--citeproc", "--resource-path",
        os.pathsep.join((".", *(path.relative_to(ROOT).as_posix() for path in (RESOLVED, MANUSCRIPT, FIGURES)))),
        "--output", str(target),
    ]
    if fmt != "pdf":
        command.append("--toc")
    if fmt == "pdf":
        command.extend([
            f"--pdf-engine={tools['xelatex']}", "--include-in-header",
            PANDOC_PREAMBLE.relative_to(ROOT).as_posix(),
        ])
    elif fmt == "html":
        command.extend([
            "--to", "html5", "--embed-resources", "--math-method=mathml",
            "--include-before-body", PANDOC_HTML_COVER.relative_to(ROOT).as_posix(),
        ])
    elif fmt == "epub":
        command.extend([
            "--to", "epub3", "--math-method=mathml", "--epub-cover-image", COVER_PNG.relative_to(ROOT).as_posix(),
        ])
    else:
        command.extend(["--to", fmt])
    return command


def render_tool_names(fmt: str) -> tuple[str, ...]:
    return ("pandoc", "pandoc-crossref", "xelatex", "qpdf") if fmt == "pdf" else ("pandoc", "pandoc-crossref")


def render_toolchain(fmt: str) -> tuple[dict[str, str], dict[str, Any]]:
    executables: dict[str, str] = {}
    tools: dict[str, Any] = {}
    for name in render_tool_names(fmt):
        executable = shutil.which(name)
        if not executable:
            raise ManuscriptError(f"{name} is required for {fmt} rendering")
        result = subprocess.run(
            [executable, "--version"], cwd=ROOT, stdin=subprocess.DEVNULL,
            capture_output=True, text=True, check=False, timeout=15,
        )
        # The first line names the tool and release; later lines can carry host
        # paths (Pandoc's user data directory). The sha256 binds the exact binary.
        version = next(iter((result.stdout or result.stderr).strip().splitlines()), "").strip()
        if result.returncode or not version:
            raise ManuscriptError(f"cannot identify rendering tool: {name}")
        executables[name] = executable
        tools[name] = {"sha256": sha256(Path(executable)), "version": version}
    pandoc = re.match(r"pandoc (\d+(?:\.\d+)+)", tools["pandoc"]["version"])
    crossref = re.search(r"built with Pandoc v(\d+(?:\.\d+)+)", tools["pandoc-crossref"]["version"])
    if pandoc and crossref and pandoc[1] != crossref[1]:
        raise ManuscriptError(f"pandoc-crossref was built for Pandoc {crossref[1]}, but Pandoc {pandoc[1]} is selected")
    try:
        packages = {name: metadata.version(name) for name in ("jsonschema", "PyYAML", "matplotlib")}
    except metadata.PackageNotFoundError as exc:
        raise ManuscriptError(f"missing rendering dependency: {exc}") from exc
    return executables, {
        "python": sys.version,
        "platform": f"{platform.system()}/{platform.machine()}",
        "packages": packages,
        "tools": tools,
    }


def render_context(fmt: str, toolchain: dict[str, Any]) -> dict[str, Any]:
    return {
        "format": fmt,
        "inputs": render_input_records(),
        "command": render_command(
            fmt, publication_path(fmt).relative_to(ROOT),
            {name: name for name in render_tool_names(fmt)},
        ),
        "environment": render_environment(),
        "toolchain": toolchain,
    }


def render_record_errors(record: Any, fmt: str, inputs: list[dict[str, str]]) -> list[str]:
    prefix = f"{fmt} render provenance"
    if not isinstance(record, dict):
        return [f"{prefix} is missing; render --format {fmt} is required"]
    errors: list[str] = []
    if set(record) != {"schema", "context", "sha256", "output"} or record.get("schema") != RENDER_SCHEMA:
        errors.append(f"{prefix} has invalid schema or fields")
    context = record.get("context")
    if not isinstance(context, dict):
        return errors + [f"{prefix}.context must be an object"]
    if set(context) != {"format", "inputs", "command", "environment", "toolchain"}:
        errors.append(f"{prefix}.context has invalid fields")
    if context.get("format") != fmt or context.get("inputs") != inputs:
        errors.append(f"{prefix} is stale: input closure differs")
    names = {name: name for name in render_tool_names(fmt)}
    if context.get("command") != render_command(fmt, publication_path(fmt).relative_to(ROOT), names):
        errors.append(f"{prefix} is stale: command differs")
    if context.get("environment") != render_environment():
        errors.append(f"{prefix} is stale: environment differs")
    toolchain = context.get("toolchain")
    if not isinstance(toolchain, dict) or set(toolchain) != {"python", "platform", "packages", "tools"}:
        errors.append(f"{prefix}.toolchain is incomplete")
    else:
        if not all(isinstance(toolchain.get(key), str) and toolchain[key].strip() for key in ("python", "platform")):
            errors.append(f"{prefix}.toolchain runtime identity is incomplete")
        packages = toolchain.get("packages")
        if (
            not isinstance(packages, dict) or set(packages) != {"jsonschema", "PyYAML", "matplotlib"}
            or not all(isinstance(value, str) and value.strip() for value in packages.values())
        ):
            errors.append(f"{prefix}.toolchain package identity is incomplete")
        tools = toolchain.get("tools")
        if not isinstance(tools, dict) or set(tools) != set(names):
            errors.append(f"{prefix}.toolchain tools are incomplete")
        else:
            for name, tool in tools.items():
                if (
                    not isinstance(tool, dict) or set(tool) != {"sha256", "version"}
                    or not isinstance(tool.get("sha256"), str) or not HASH_PATTERN.fullmatch(tool["sha256"])
                    or not isinstance(tool.get("version"), str) or not tool["version"].strip()
                ):
                    errors.append(f"{prefix}.toolchain tool identity is invalid: {name}")
    digest = hashlib.sha256(canonical_json(context).encode("utf-8")).hexdigest()
    if record.get("sha256") != digest:
        errors.append(f"{prefix} fingerprint mismatch")
    errors.extend(_manifest_record_errors(
        [record.get("output")], label=f"{fmt} rendered output",
        expected_paths={publication_path(fmt).relative_to(ROOT).as_posix()}, require_bytes=True,
    ))
    return errors


def manifest_content(*, require_rendered: bool) -> dict[str, Any]:
    _, source, export, release_manifest, report = ontology_state(strict=True)
    values = flatten_variables(source, export, release_manifest, report)
    inputs = render_input_records()
    renders: dict[str, Any] = {}
    errors: list[str] = []
    for fmt in FORMATS:
        receipt = read_render_receipt(fmt)
        if receipt is not None:
            renders[fmt] = receipt
        if require_rendered:
            errors.extend(render_record_errors(receipt, fmt, inputs))
    if errors:
        raise ManuscriptError("\n- ".join(errors))
    expected = generated_files()
    for fmt in renders:
        expected.extend([publication_path(fmt), render_receipt_path(fmt)])
    artifacts: list[dict[str, Any]] = []
    for path in expected:
        if not path.is_file():
            raise ManuscriptError(f"missing manuscript artifact: {path.relative_to(ROOT)}")
        artifacts.append({
            "path": path.relative_to(ROOT).as_posix(),
            "sha256": sha256(path), "bytes": path.stat().st_size,
        })
    return {
        "schema": MANIFEST_SCHEMA,
        "release": source["release"],
        "source": {"path": "ontology.source.json", "sha256": sha256(ROOT / "ontology.source.json")},
        "inputs": inputs,
        "counts": values["counts"],
        "sections": len(FRONTMATTER_FILES) + len(SECTION_FILES),
        "figures": len(FIGURE_SPECS),
        "formats": [fmt for fmt in FORMATS if fmt in renders],
        "renders": renders,
        "artifacts": artifacts,
    }


def write_manifest(*, require_rendered: bool) -> None:
    write_text(MANIFEST_PATH, canonical_json(manifest_content(require_rendered=require_rendered)))


def _manifest_path(value: Any, label: str) -> tuple[Path | None, str | None]:
    if not isinstance(value, str) or not value.strip():
        return None, f"{label} must be a non-empty relative path"
    normalized = value.replace("\\", "/")
    pure = PurePosixPath(normalized)
    if not pure.parts or "\x00" in normalized or pure.is_absolute() or any(":" in part for part in pure.parts) or ".." in pure.parts:
        return None, f"{label} must stay within the repository: {value!r}"
    path = ROOT.joinpath(*pure.parts)
    try:
        path.resolve().relative_to(ROOT.resolve())
    except (OSError, ValueError, RuntimeError):
        return None, f"{label} must stay within the repository: {value!r}"
    return path, None


def _manifest_record_errors(
    records: Any,
    *,
    label: str,
    expected_paths: set[str],
    require_bytes: bool,
) -> list[str]:
    if not isinstance(records, list):
        return [f"manuscript manifest {label} must be an array"]
    errors: list[str] = []
    observed: set[str] = set()
    for index, item in enumerate(records, start=1):
        prefix = f"{label}[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{prefix} must be an object")
            continue
        allowed_fields = {"path", "sha256", "bytes"} if require_bytes else {"path", "sha256"}
        unexpected = sorted(set(item) - allowed_fields)
        if unexpected:
            errors.append(f"{prefix} contains unexpected fields: {', '.join(unexpected)}")
        path_value = item.get("path")
        path, path_error = _manifest_path(path_value, f"{prefix}.path")
        if path_error:
            errors.append(path_error)
            continue
        assert path is not None and isinstance(path_value, str)
        if path_value in observed:
            errors.append(f"duplicate manuscript manifest path: {path_value}")
        observed.add(path_value)
        if not isinstance(item.get("sha256"), str) or not HASH_PATTERN.fullmatch(item["sha256"]):
            errors.append(f"{prefix}.sha256 must be a lowercase SHA-256 hash")
        if not path.is_file():
            errors.append(f"missing manifest path: {path_value}")
            continue
        if isinstance(item.get("sha256"), str) and HASH_PATTERN.fullmatch(item["sha256"]) and sha256(path) != item["sha256"]:
            errors.append(f"manifest hash mismatch: {path_value}")
        if require_bytes:
            if not isinstance(item.get("bytes"), int) or item["bytes"] < 0:
                errors.append(f"{prefix}.bytes must be a non-negative integer")
            elif item["bytes"] != path.stat().st_size:
                errors.append(f"manifest byte count mismatch: {path_value}")
    missing = sorted(expected_paths - observed)
    extra = sorted(observed - expected_paths)
    if missing:
        errors.append("manuscript manifest is missing paths: " + ", ".join(missing))
    if extra:
        errors.append("manuscript manifest contains unexpected paths: " + ", ".join(extra))
    return errors


def validate_manifest_document(manifest: Any, *, require_rendered: bool) -> list[str]:
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return ["manuscript manifest root must be an object"]
    required = {"schema", "release", "source", "inputs", "counts", "sections", "figures", "formats", "artifacts", "renders"}
    unexpected = sorted(set(manifest) - required)
    if unexpected:
        errors.append("manuscript manifest contains unexpected fields: " + ", ".join(unexpected))
    missing = sorted(required - set(manifest))
    if missing:
        errors.append("manuscript manifest is missing fields: " + ", ".join(missing))
    if manifest.get("schema") != MANIFEST_SCHEMA:
        errors.append("invalid manuscript manifest schema; render --format all is required for bound publications")
    release = manifest.get("release")
    if isinstance(release, dict):
        unexpected_release = sorted(set(release) - {"version", "label", "date"})
        if unexpected_release:
            errors.append("manuscript manifest release contains unexpected fields: " + ", ".join(unexpected_release))
    if not isinstance(release, dict) or not all(isinstance(release.get(field), str) and release[field].strip() for field in ("version", "label", "date")):
        errors.append("manuscript manifest release metadata is incomplete")
    elif not re.fullmatch(r"v(?:0|[1-9][0-9]*)", release["version"]):
        errors.append("manuscript manifest release.version is invalid")
    elif not re.fullmatch(r"[12][0-9]{3}-[0-9]{2}-[0-9]{2}", release["date"]):
        errors.append("manuscript manifest release.date is invalid")
    else:
        try:
            date.fromisoformat(release["date"])
        except ValueError:
            errors.append("manuscript manifest release.date is invalid")
    source_path, source_path_error = _manifest_path((manifest.get("source") or {}).get("path") if isinstance(manifest.get("source"), dict) else None, "manuscript manifest source.path")
    if source_path_error:
        errors.append(source_path_error)
    source_record = manifest.get("source")
    if isinstance(source_record, dict):
        unexpected_source = sorted(set(source_record) - {"path", "sha256"})
        if unexpected_source:
            errors.append("manuscript manifest source contains unexpected fields: " + ", ".join(unexpected_source))
        if source_record.get("path") != "ontology.source.json":
            errors.append("manuscript manifest source.path must be ontology.source.json")
    if not isinstance(source_record, dict) or not isinstance(source_record.get("sha256"), str) or not HASH_PATTERN.fullmatch(source_record["sha256"]):
        errors.append("manuscript manifest source.sha256 is invalid")
    elif source_path is not None and source_path.is_file() and sha256(source_path) != source_record["sha256"]:
        errors.append("manuscript manifest source hash mismatch")

    expected_inputs = {path.relative_to(ROOT).as_posix() for path in render_input_paths()}
    errors.extend(_manifest_record_errors(manifest.get("inputs"), label="inputs", expected_paths=expected_inputs, require_bytes=False))
    expected_artifacts = {path.relative_to(ROOT).as_posix() for path in generated_files()}
    renders = manifest.get("renders")
    if not isinstance(renders, dict):
        errors.append("manuscript manifest renders must be an object")
        renders = {}
    if set(renders) - set(FORMATS):
        errors.append("manuscript manifest contains unsupported render formats")
    try:
        inputs = render_input_records()
        for fmt in FORMATS:
            if require_rendered or fmt in renders:
                errors.extend(render_record_errors(renders.get(fmt), fmt, inputs))
    except (ManuscriptError, OSError, ValueError, KeyError, TypeError) as exc:
        errors.append(f"cannot verify render provenance: {exc}")
    for fmt in FORMATS:
        try:
            receipt = read_render_receipt(fmt)
            if receipt != renders.get(fmt):
                errors.append(f"{fmt} render receipt disagrees with manuscript manifest")
        except ManuscriptError as exc:
            errors.append(str(exc))
        if fmt in renders:
            expected_artifacts.update({
                publication_path(fmt).relative_to(ROOT).as_posix(),
                render_receipt_path(fmt).relative_to(ROOT).as_posix(),
            })
    errors.extend(_manifest_record_errors(manifest.get("artifacts"), label="artifacts", expected_paths=expected_artifacts, require_bytes=True))

    counts = manifest.get("counts")
    if isinstance(counts, dict):
        unexpected_counts = sorted(set(counts) - {"terms", "tags", "relations", "edges"})
        if unexpected_counts:
            errors.append("manuscript manifest counts contain unexpected fields: " + ", ".join(unexpected_counts))
    if not isinstance(counts, dict) or not all(isinstance(counts.get(field), int) for field in ("terms", "tags", "relations", "edges")):
        errors.append("manuscript manifest counts are incomplete")
    else:
        try:
            source_data = json.loads((ROOT / "ontology.source.json").read_text(encoding="utf-8"))
            export_data = json.loads((ROOT / "ontology.json").read_text(encoding="utf-8"))
            expected_counts = {
                "terms": len(source_data["terms"]),
                "tags": len({term["tag"] for term in source_data["terms"] if term.get("tag")}),
                "relations": sum(len(term["relations"]) for term in source_data["terms"]),
                "edges": export_data["counts"]["edges"],
            }
            if counts != expected_counts:
                errors.append(f"manuscript manifest counts do not match ontology: {counts!r} != {expected_counts!r}")
            if isinstance(release, dict) and release != source_data["release"]:
                errors.append("manuscript manifest release does not match ontology source")
        except (OSError, UnicodeDecodeError, KeyError, TypeError, json.JSONDecodeError) as exc:
            errors.append(f"cannot verify manuscript manifest counts: {exc}")
    if manifest.get("sections") != len(FRONTMATTER_FILES) + len(SECTION_FILES):
        errors.append("manuscript manifest section count is incorrect")
    if manifest.get("figures") != len(FIGURE_SPECS):
        errors.append("manuscript manifest figure count is incorrect")
    expected_formats = list(FORMATS) if require_rendered else [fmt for fmt in FORMATS if fmt in renders]
    if manifest.get("formats") != expected_formats:
        errors.append("manuscript manifest formats are incorrect")
    return errors


def validate_manifest(*, require_rendered: bool) -> list[str]:
    if not MANIFEST_PATH.is_file():
        return [f"missing manuscript manifest: {MANIFEST_PATH.relative_to(ROOT)}"]
    try:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [f"invalid manuscript manifest: {exc}"]
    return validate_manifest_document(manifest, require_rendered=require_rendered)


def render_format(fmt: str, *, inputs_sha256: str | None = None) -> None:
    errors = validate_images()
    if errors:
        raise ManuscriptError("render image validation failed:\n- " + "\n- ".join(errors))
    tools, toolchain = render_toolchain(fmt)
    context = render_context(fmt, toolchain)
    if inputs_sha256 is not None and render_inputs_sha256(context["inputs"]) != inputs_sha256:
        raise ManuscriptError("render inputs differ from the checked generation")
    output_path = publication_path(fmt)
    if not output_path.resolve().is_relative_to(ROOT.resolve()):
        raise ManuscriptError(f"{fmt} publication path escapes repository")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    environment = os.environ.copy()
    environment.update(context["environment"])
    with tempfile.TemporaryDirectory(prefix=".render-", dir=output_path.parent) as directory:
        staged = Path(directory) / output_path.name
        result = subprocess.run(
            render_command(fmt, staged, tools), cwd=ROOT, env=environment,
            stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False,
        )
        if result.returncode:
            detail = (result.stderr or result.stdout).strip().splitlines()
            raise ManuscriptError(f"{fmt} rendering failed: {detail[-1] if detail else 'unknown error'}")
        content_failure = next(
            (line.strip() for line in result.stderr.splitlines() if PANDOC_CONTENT_FAILURE.search(line)),
            None,
        )
        if content_failure:
            raise ManuscriptError(f"{fmt} rendering degraded manuscript content: {content_failure}")
        if not staged.is_file() or staged.stat().st_size == 0:
            raise ManuscriptError(f"{fmt} rendering produced no publication")
        if fmt == "pdf":
            normalize_pdf(staged, tools["qpdf"])
        elif fmt == "docx":
            normalize_docx(staged)
        elif fmt == "epub":
            normalize_epub(staged)
        if staged.stat().st_size == 0:
            raise ManuscriptError(f"{fmt} normalization produced no publication")
        _, after_toolchain = render_toolchain(fmt)
        if render_context(fmt, after_toolchain) != context:
            raise ManuscriptError(f"{fmt} inputs or toolchain changed during rendering")
        record = {
            "schema": RENDER_SCHEMA,
            "context": context,
            "sha256": hashlib.sha256(canonical_json(context).encode("utf-8")).hexdigest(),
            "output": {
                "path": output_path.relative_to(ROOT).as_posix(),
                "sha256": sha256(staged), "bytes": staged.stat().st_size,
            },
        }
        receipt = Path(directory) / "render.json"
        receipt.write_text(canonical_json(record), encoding="utf-8")
        staged.replace(output_path)
        receipt.replace(render_receipt_path(fmt))


def normalize_pdf(path: Path, qpdf: str) -> None:
    qdf = path.with_suffix(".qdf.pdf")
    temporary = path.with_suffix(".deterministic.pdf")
    result = subprocess.run(
        [qpdf, "--qdf", "--object-streams=disable", "--stream-data=uncompress", str(path), str(qdf)],
        cwd=ROOT,
        env={**os.environ, **render_environment()},
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        detail = (result.stderr or result.stdout).strip().splitlines()
        raise ManuscriptError(f"PDF normalization failed: {detail[-1] if detail else 'unknown error'}")
    data = qdf.read_bytes()
    font_pairs = re.findall(rb"([A-Z]{6})\+([A-Za-z0-9_-]+)", data)
    bases = sorted({re.sub(rb"-(?:Identity-H|UTF16)$", b"", suffix) for _, suffix in font_pairs})
    base_numbers = {base: f"{index:06d}".encode("ascii") for index, base in enumerate(bases)}
    replacements: dict[bytes, bytes] = {}
    for prefix, suffix in font_pairs:
        base = re.sub(rb"-(?:Identity-H|UTF16)$", b"", suffix)
        replacements[prefix + b"+"] = base_numbers[base] + b"+"
    for original, replacement in replacements.items():
        data = data.replace(original, replacement)
    fixed_qdf = qdf.with_suffix(".fixed.pdf")
    fixed_qdf.write_bytes(data)
    result = subprocess.run(
        [qpdf, "--static-id", "--stream-data=compress", str(fixed_qdf), str(temporary)],
        cwd=ROOT,
        env={**os.environ, **render_environment()},
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        detail = (result.stderr or result.stdout).strip().splitlines()
        raise ManuscriptError(f"PDF normalization failed: {detail[-1] if detail else 'unknown error'}")
    normalized = temporary.read_bytes()
    normalized = re.sub(
        rb"/ID \[<[0-9a-fA-F]{32}><([0-9a-fA-F]{32})>\]",
        rb"/ID [<00000000000000000000000000000000><\1>]",
        normalized,
        count=1,
    )
    temporary.write_bytes(normalized)
    temporary.replace(path)
    for temporary_path in (qdf, fixed_qdf):
        if temporary_path.exists():
            temporary_path.unlink()


def normalize_docx(path: Path) -> None:
    """Replace inherited Office accent colors while retaining all native document structures."""
    temporary = path.with_suffix(".editorial.docx")
    with zipfile.ZipFile(path) as source, zipfile.ZipFile(temporary, "w") as target:
        styles = source.read("word/styles.xml")
        for entry in source.infolist():
            content = source.read(entry)
            if entry.filename == "word/styles.xml":
                def ink(match: re.Match[bytes]) -> bytes:
                    red = b'w:styleId="Hyperlink"' in match[0]
                    color = b"A31319" if red else b"111111"
                    return re.sub(rb"<w:color\b[^>]*/>", b'<w:color w:val="' + color + b'"/>', match[0])
                content = re.sub(rb"<w:style\b[^>]*>.*?</w:style>", ink, styles, flags=re.S)
            target.writestr(entry, content)
    temporary.replace(path)


def normalize_epub(path: Path) -> None:
    day = parse_edition_date(read_edition()["date"])
    zip_date = (day.year, day.month, day.day, 0, 0, 0)
    inputs = (RESOLVED / "combined.md", PANDOC_METADATA, COVER_PNG)
    identifier = hashlib.sha256("".join(sha256(item) for item in inputs).encode("ascii")).hexdigest()
    uuid = f"urn:uuid:{identifier[:8]}-{identifier[8:12]}-{identifier[12:16]}-{identifier[16:20]}-{identifier[20:32]}"
    with zipfile.ZipFile(path, "r") as archive:
        names = archive.namelist()
        contents: dict[str, bytes] = {}
        for name in names:
            contents[name] = archive.read(name)
    for name, content in list(contents.items()):
        if name.endswith(".css"):
            contents[name] += b"\nbody { color:#111; background:white; } a, a:visited { color:#a31319; }\n"
        if name.endswith(".opf") or name.endswith(".ncx"):
            contents[name] = re.sub(rb"urn:uuid:[0-9a-fA-F-]+", uuid.encode("ascii"), content)
    cover_pages = [name for name in contents if PurePosixPath(name).name == "cover.xhtml"]
    if len(cover_pages) != 1:
        raise ManuscriptError("EPUB must contain one cover page")
    cover = cover_pages[0]
    alternative = cover_alternative(load_yaml(MANUSCRIPT / "config.yaml"))
    label = html.escape(alternative, quote=True).encode("utf-8")
    if b"<svg " in contents[cover]:
        title = b'<title id="ontology-cover-title">' + label + b'</title>'
        contents[cover] = re.sub(
            rb'(<svg\b[^>]*?)>',
            lambda opening: opening[1] + b' role="img" aria-labelledby="ontology-cover-title">' + title,
            contents[cover], count=1,
        )
    elif b"<img " in contents[cover]:
        attr = b'alt="' + label + b'"'
        contents[cover] = re.sub(rb'alt="[^"]*"', lambda _: attr, contents[cover], count=1)
        if attr not in contents[cover]:
            contents[cover] = contents[cover].replace(b"<img ", b"<img " + attr + b" ", 1)
    else:
        raise ManuscriptError("EPUB cover is missing its image")
    temporary = path.with_suffix(".deterministic.epub")
    with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        ordered = ["mimetype"] + sorted(name for name in contents if name != "mimetype")
        for name in ordered:
            info = zipfile.ZipInfo(name, date_time=zip_date)
            info.create_system = 0
            info.external_attr = 0
            info.extra = b""
            info.comment = b""
            info.compress_type = zipfile.ZIP_STORED if name == "mimetype" else zipfile.ZIP_DEFLATED
            archive.writestr(info, contents[name])
    temporary.replace(path)


def render(
    formats: str, *, edition_date: str | None = None, inputs_sha256: str | None = None,
) -> None:
    if inputs_sha256 is not None:
        if formats != "all" or edition_date is not None:
            raise ManuscriptError("checked inputs require --format all and their original edition date")
        if render_inputs_sha256(render_input_records()) != inputs_sha256:
            raise ManuscriptError("render inputs differ from the checked generation")
    errors = generate(check=inputs_sha256 is not None, edition_date=edition_date)
    if errors:
        raise ManuscriptError("generation failed:\n- " + "\n- ".join(errors))
    errors = validate_document_structure() + validate_references_and_labels() + validate_claim_ledger()
    if errors:
        raise ManuscriptError("render preflight failed:\n- " + "\n- ".join(errors))
    selected = list(FORMATS) if formats == "all" else [formats]
    for fmt in selected:
        render_format(fmt, inputs_sha256=inputs_sha256)
    # Preserve other formats' original receipts, including stale provenance.
    write_manifest(require_rendered=formats == "all")


def validate(*, strict: bool) -> int:
    errors = generate(check=True)
    errors.extend(validate_document_structure())
    errors.extend(validate_references_and_labels())
    errors.extend(validate_claim_ledger())
    errors.extend(validate_images())
    errors.extend(lexical_hygiene())
    errors.extend(validate_manifest(require_rendered=True))
    if strict:
        for path in (OUTPUT / "pdf" / "active_inference_ontology.pdf", OUTPUT / "html" / "active_inference_ontology.html", OUTPUT / "docx" / "active_inference_ontology.docx", OUTPUT / "epub" / "active_inference_ontology.epub"):
            if not path.is_file() or path.stat().st_size == 0:
                errors.append(f"rendered artifact is missing or empty: {path.relative_to(ROOT)}")
    if errors:
        print("Manuscript validation failed:", file=sys.stderr)
        for error in sorted(set(errors)):
            print(f"- {error}", file=sys.stderr)
        return 1
    print(
        f"Manuscript validation passed: {len(FRONTMATTER_FILES)} opening plates, "
        f"{len(SECTION_FILES)} body sections, {len(FIGURE_SPECS)} figures, {len(FORMATS)} rendered formats."
    )
    return 0


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    generate_parser = sub.add_parser("generate")
    generate_parser.add_argument("--check", action="store_true")
    generate_parser.add_argument("--date", help="override the edition date in YYYY-MM-DD format")
    validate_parser = sub.add_parser("validate")
    validate_parser.add_argument("--strict", action="store_true")
    render_parser = sub.add_parser("render")
    render_parser.add_argument("--format", choices=("all", "pdf", "html", "docx", "epub"), default="all")
    render_parser.add_argument("--date", help="override the edition date in YYYY-MM-DD format")
    render_parser.add_argument(
        "--inputs-sha256", help="render all formats from the exact input digest printed by generate --check",
    )
    sub.add_parser("check")
    sub.add_parser("manifest")
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    args = make_parser().parse_args(list(argv) if argv is not None else None)
    try:
        if args.command == "generate":
            errors = generate(check=args.check, edition_date=args.date)
            if errors:
                raise ManuscriptError("generation check failed:\n- " + "\n- ".join(errors))
            if args.check:
                print("Manuscript sources and figures are current.")
                if os.environ.get("MANUSCRIPT_PORTABLE_CHECK") != "1":
                    print("Render inputs SHA-256", render_inputs_sha256(render_input_records()))
            else:
                print("Generated manuscript variables, figures, and resolved source.")
            return 0
        if args.command == "render":
            render(args.format, edition_date=args.date, inputs_sha256=args.inputs_sha256)
            print(f"Rendered manuscript format: {args.format}")
            return 0
        if args.command == "manifest":
            write_manifest(require_rendered=True)
            print(f"Wrote {MANIFEST_PATH.relative_to(ROOT)}")
            return 0
        if args.command in {"validate", "check"}:
            return validate(strict=args.command == "validate" and args.strict or args.command == "check")
    except (ManuscriptError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
