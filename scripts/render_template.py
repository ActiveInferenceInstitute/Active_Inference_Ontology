#!/usr/bin/env python3
"""Render the resolved ontology manuscript with docxology/template Stage 03."""

from __future__ import annotations

import argparse
import io
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

if __package__:
    from . import manuscript
else:
    import manuscript

TEMPLATE_REVISION = "3f9062541a2c3f10b65ac1cf55ee80c2efaf169d"
PROJECT = "active_inference_ontology"
STAGE = "scripts/pipeline/stage_03_render.py"
AUXILIARY = ("config.yaml", "preamble.md", "references.bib")
PUBLICATIONS = (
    f"pdf/{PROJECT}_combined.pdf",
    "web/index.html",
    f"docx/{PROJECT}_combined.docx",
    f"epub/{PROJECT}_combined.epub",
)
PDF_VALIDATION = """\
import json
import sys
from pathlib import Path

from infrastructure.validation.content.pdf_validator import validate_pdf_rendering

report = validate_pdf_rendering(Path(sys.argv[1]), n_words=0)
print(json.dumps(report, indent=2))
raise SystemExit(1 if report["summary"]["has_issues"] else 0)
"""


def stage_project(project: Path) -> Path:
    """Provide Template with our pre-resolved paper and generated figures."""
    source = project / "docs" / "manuscript"
    output = project / "output"
    resolved = output / "manuscript"
    source.mkdir(parents=True)
    resolved.mkdir(parents=True)
    for name in (*manuscript.FRONTMATTER_FILES, *manuscript.SECTION_FILES):
        shutil.copyfile(manuscript.MANUSCRIPT / name, source / name)
        shutil.copyfile(manuscript.RESOLVED / name, resolved / name)
    for name in AUXILIARY:
        shutil.copyfile(manuscript.MANUSCRIPT / name, source / name)
    shutil.copyfile(manuscript.NATIVE_CONFIG, resolved / "config.yaml")
    for directory in (source, resolved):
        asset = directory / "assets" / manuscript.COVER_PNG.name
        asset.parent.mkdir(parents=True)
        shutil.copyfile(manuscript.COVER_PNG, asset)
    figures = output / "figures"
    figures.mkdir()
    for name in ("figure_registry.json", *(f"{spec[0]}.png" for spec in manuscript.FIGURE_SPECS)):
        shutil.copyfile(manuscript.FIGURES / name, figures / name)
    return output


def run_template(
    python: Path, args: list[str], root: Path, environment: dict[str, str], label: str
) -> str:
    result = subprocess.run(
        [str(python), *args], cwd=root, env=environment, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False,
    )
    if result.returncode:
        detail = "\n".join(result.stdout.splitlines()[-65:])
        raise manuscript.ManuscriptError(f"{label} failed:\n{detail}")
    return result.stdout


def render(template: Path, template_python: Path, destination: Path) -> None:
    if destination.exists() or destination.is_symlink():
        raise ValueError(f"choose a new Template output directory: {destination}")
    if not template_python.is_file():
        raise ValueError(f"Template Python is missing: {template_python}")
    errors = manuscript.generate(check=True)
    if errors:
        raise manuscript.ManuscriptError(
            "generate fresh manuscript inputs first:\n- " + "\n- ".join(errors)
        )

    archive = subprocess.run(
        ["git", "-C", str(template), "archive", "--format=tar.gz", TEMPLATE_REVISION,
         "infrastructure", "scripts", "pyproject.toml", "uv.lock"],
        capture_output=True,
        check=False,
    )
    if archive.returncode:
        detail = archive.stderr.decode(errors="replace").strip()
        raise ValueError(f"Template checkout must contain {TEMPLATE_REVISION}: {detail}")

    with tempfile.TemporaryDirectory(prefix="ontology-template-") as directory:
        root = Path(directory)
        with tarfile.open(fileobj=io.BytesIO(archive.stdout), mode="r:gz") as source:
            source.extractall(root, filter="data")
        staged_output = stage_project(root / "projects" / "active" / PROJECT)
        environment = os.environ.copy()
        for fmt in (*manuscript.FORMATS, "slides"):
            environment.pop(f"ENABLE_{fmt.upper()}", None)
        environment.update(manuscript.render_environment())
        render_log = run_template(
            template_python, [STAGE, "--project", f"active/{PROJECT}", "--skip-manuscript-hydration"],
            root, environment, "Template Stage 03",
        )
        missing = [
            path for path in PUBLICATIONS
            if not (staged_output / path).is_file() or not (staged_output / path).stat().st_size
        ]
        if missing:
            raise manuscript.ManuscriptError("Template output is missing: " + ", ".join(missing))
        pdf = staged_output / PUBLICATIONS[0]
        validation_log = run_template(
            template_python,
            ["-c", PDF_VALIDATION, str(pdf)],
            root, environment, "Template PDF validation",
        )
        (staged_output / "template-stage-03.log").write_text(render_log, encoding="utf-8")
        (staged_output / "template-pdf-validation.log").write_text(validation_log, encoding="utf-8")
        shutil.copytree(staged_output, destination)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", type=Path, required=True, help="local docxology/template checkout")
    parser.add_argument("--template-python", type=Path, help="Template environment's Python executable")
    parser.add_argument("--output", type=Path, required=True, help="new directory for the native outputs")
    args = parser.parse_args()
    template = args.template.expanduser().absolute()
    python = (args.template_python or template / ".venv" / "bin" / "python").expanduser().absolute()
    destination = args.output.expanduser().absolute()
    try:
        render(template, python, destination)
    except (manuscript.ManuscriptError, OSError, ValueError, tarfile.TarError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"Template Stage 03 ({TEMPLATE_REVISION[:12]}) rendered:")
    for publication in PUBLICATIONS:
        print(f"  {destination / publication}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
