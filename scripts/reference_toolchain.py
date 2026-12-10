#!/usr/bin/env python3
"""Fingerprint the figure rasterization toolchain and compare it with the reference host.

The committed manuscript figures (``docs/manuscript/output/figures/*.png``) are
byte-reproducible only on the toolchain that rendered them. The owner chose the
Institute workstation (host ``institute``) as the reference rasterizer on
2026-12-09; its fingerprint is recorded in ``docs/development/reference-toolchain.json``.

    python scripts/reference_toolchain.py            # print this host's toolchain JSON
    python scripts/reference_toolchain.py --check    # exit 0 when it matches the reference
    python scripts/reference_toolchain.py --write    # record this host as the reference

``./run.sh manuscript`` byte-compares figures when ``--check`` passes and falls back to
``MANUSCRIPT_PORTABLE_CHECK=1`` otherwise. This script is deliberately outside the
manuscript render-input closure (``scripts/manuscript.py``), so changing it never
invalidates render receipts.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "docs" / "development" / "reference-toolchain.json"
# Families and weights scripts/manuscript_figures.py and manuscript_cover.py draw with.
FONTS = (("DejaVu Sans", "normal"), ("DejaVu Sans", "bold"), ("DejaVu Serif", "normal"), ("DejaVu Serif", "bold"))


def toolchain() -> dict[str, Any]:
    """Everything that decides figure bytes, with no host-specific paths."""
    import matplotlib
    import matplotlib.ft2font
    import numpy
    from matplotlib import font_manager

    data_dir = Path(matplotlib.get_data_path()).resolve()
    fonts = {}
    for family, weight in FONTS:
        path = Path(font_manager.findfont(font_manager.FontProperties(family=family, weight=weight),
                                          fallback_to_default=False)).resolve()
        source = f"matplotlib:{path.relative_to(data_dir).as_posix()}" if path.is_relative_to(data_dir) else path.name
        fonts[f"{family} {weight}"] = {"file": source, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    facts: dict[str, Any] = {
        "platform": f"{platform.system()}-{platform.machine()}",
        "python": platform.python_version(),
        "matplotlib": matplotlib.__version__,
        "numpy": numpy.__version__,
        "freetype": matplotlib.ft2font.__freetype_version__,
        "fonts": fonts,
    }
    canonical = json.dumps(facts, sort_keys=True, separators=(",", ":")).encode()
    facts["fingerprint"] = hashlib.sha256(canonical).hexdigest()[:16]
    return facts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="compare with the recorded reference")
    mode.add_argument("--write", action="store_true", help="record this host as the reference")
    args = parser.parse_args(argv)
    try:
        current = toolchain()
    except (ImportError, OSError, ValueError) as exc:
        print(f"reference toolchain: cannot fingerprint this host: {exc}", file=sys.stderr)
        return 2
    if args.write:
        REFERENCE.write_text(json.dumps(current, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"recorded {current['fingerprint']} in {REFERENCE.relative_to(ROOT)}")
        return 0
    if not args.check:
        print(json.dumps(current, indent=2, sort_keys=True))
        return 0
    reference = json.loads(REFERENCE.read_text(encoding="utf-8"))
    if reference.get("fingerprint") == current["fingerprint"]:
        print(f"reference toolchain: match ({current['fingerprint']})")
        return 0
    differing = sorted(key for key in set(reference) | set(current) if reference.get(key) != current.get(key))
    print(f"reference toolchain: this host differs ({', '.join(differing)})", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
