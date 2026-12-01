"""Serve the instrument folders and local releases at their repository paths."""

import posixpath
from pathlib import Path

from mkdocs.structure.files import File

ROOT = Path(__file__).resolve().parents[1]


def on_files(files, config):
    for folder, patterns in {
        "instruments": [
            "README.md",
            "*/README.md",
            "*/*.toml",
            "*/drawings/*.svg",
            "*/references/*.png",
        ],
        "releases": ["README.md", "*/*.pdf"],
    }.items():
        for pattern in patterns:
            for path in sorted((ROOT / folder).glob(pattern)):
                uri = path.relative_to(ROOT).as_posix()
                files.append(File.generated(config, uri, abs_src_path=str(path)))

    # Keep the original published drawing addresses for the lab echelles.
    for name in ("nifs-echelle-plan.svg", "fujii-echelle-plan.svg", "raman-spectrometer.svg"):
        path = next((ROOT / "instruments").glob(f"*/drawings/{name}"))
        files.append(File.generated(config, f"drawings/{name}", abs_src_path=str(path)))
    return files


def on_page_markdown(markdown, page, config, files):
    """Rewrite checkout-relative links from docs/ to the two top-level collections."""
    if page.file.generated_by:
        return markdown
    parent = posixpath.dirname(page.file.src_uri)
    for folder in ("instruments", "releases"):
        source = posixpath.relpath(f"../{folder}", parent)
        published = posixpath.relpath(folder, parent)
        markdown = markdown.replace(f"]({source}/", f"]({published}/")
    return markdown
