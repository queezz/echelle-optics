"""MkDocs hook: serve the packaged instrument drawings at ``drawings/<name>.svg``.

The drawings live once, as package data in ``src/echelle_optics/data/drawings``, so that
code using the package can open them; this hook adds them to the site without a copy in
``docs/``.
"""

from __future__ import annotations

from pathlib import Path

from mkdocs.structure.files import File

DRAWINGS = Path(__file__).resolve().parents[1] / "src" / "echelle_optics" / "data" / "drawings"


def on_files(files, config):
    for svg in sorted(DRAWINGS.glob("*.svg")):
        files.append(File.generated(config, f"drawings/{svg.name}", abs_src_path=str(svg)))
    return files
