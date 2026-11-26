"""The lab's echelle spectrometers and cameras, read from settings files.

Each instrument is one TOML file in ``data/instruments/`` and each camera one in
``data/cameras/``; drawings of the instruments are SVG files in ``data/drawings/``.
The files are the record: every number names its source, and disagreements between
sources are kept as ``[[open]]`` entries rather than settled here.

This module reads those files and builds the optical model from them::

    from echelle_optics import load_instrument

    raman = load_instrument("raman")
    spec = raman.spectrometer()            # with its current camera
    table = spec.order_table(*raman.orders)

Instruments and cameras are looked up by id or by any of their aliases, ignoring case.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover - Python 3.10
    import tomli as tomllib

from .detector import Detector
from .grating import EchelleGrating
from .spectrometer import EchelleSpectrometer

__all__ = [
    "Camera",
    "Instrument",
    "list_instruments",
    "load_instrument",
    "list_cameras",
    "load_camera",
    "drawing_path",
    "INSTRUMENTS_DIR",
    "CAMERAS_DIR",
    "DRAWINGS_DIR",
]

DATA_DIR = Path(__file__).parent / "data"
INSTRUMENTS_DIR = DATA_DIR / "instruments"
CAMERAS_DIR = DATA_DIR / "cameras"
DRAWINGS_DIR = DATA_DIR / "drawings"

SCHEMA = 1


@dataclass(frozen=True)
class Camera:
    """A camera as its settings file describes it.

    ``width_px`` and ``height_px`` are the sensor's own read-out columns and rows.
    ``reader`` names the package that reads its frames (``sif_parser``, ``orca-flash``,
    ``tiff``). The whole file is kept in ``settings``.
    """

    id: str
    name: str
    maker: str
    model: str
    width_px: int
    height_px: int
    pixel_size_um: float
    reader: str
    settings: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def detector(self) -> Detector:
        """Return the sensor as a :class:`Detector`."""
        return Detector(
            width_px=self.width_px,
            height_px=self.height_px,
            pixel_size_um=self.pixel_size_um,
        )


@dataclass(frozen=True)
class Instrument:
    """An echelle spectrometer as its settings file describes it.

    ``cameras`` lists the camera ids used on it, the one mounted now first.
    ``focal_length_mm`` is the imaging (camera-side) focal length, the one that sets the
    linear dispersion on the sensor. The whole file is kept in ``settings``.
    """

    id: str
    name: str
    cameras: tuple[str, ...]
    drawings: tuple[str, ...]
    grooves_per_mm: float
    blaze_deg: float
    focal_length_mm: float
    settings: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    @property
    def default_camera(self) -> str | None:
        """Id of the camera mounted now, or ``None`` if none is recorded."""
        return self.cameras[0] if self.cameras else None

    @property
    def orders(self) -> tuple[int, int] | None:
        """``(first, last)`` diffraction order, or ``None`` where no source states them."""
        orders = self.settings.get("orders", {})
        if "first" in orders and "last" in orders:
            return int(orders["first"]), int(orders["last"])
        return None

    @property
    def open_questions(self) -> list[dict[str, str]]:
        """The ``[[open]]`` entries: points the sources leave unsettled."""
        return list(self.settings.get("open", []))

    def grating(self) -> EchelleGrating:
        """Return the echelle grating."""
        return EchelleGrating(grooves_per_mm=self.grooves_per_mm, blaze_deg=self.blaze_deg)

    def spectrometer(self, camera: str | Camera | None = None) -> EchelleSpectrometer:
        """Return the optical model with *camera* (default: the one mounted now).

        Any known camera may be given, not only those listed for the instrument, so that
        a rebuild with another camera can be modelled.
        """
        if camera is None:
            if self.default_camera is None:
                raise ValueError(f"instrument {self.id!r} records no camera; pass one")
            camera = self.default_camera
        cam = camera if isinstance(camera, Camera) else load_camera(camera)
        return EchelleSpectrometer(
            grating=self.grating(),
            detector=cam.detector(),
            focal_length_mm=self.focal_length_mm,
        )

    def drawing_paths(self) -> list[Path]:
        """Return the paths of this instrument's drawings."""
        return [drawing_path(name) for name in self.drawings]


# ---------------------------------------------------------------------------
# Reading the files
# ---------------------------------------------------------------------------


def _read(path: Path, required: tuple[str, ...]) -> dict[str, Any]:
    with path.open("rb") as f:
        data = tomllib.load(f)
    if data.get("schema") != SCHEMA:
        raise ValueError(f"{path.name}: schema {data.get('schema')!r}, expected {SCHEMA}")
    if data.get("id") != path.stem:
        raise ValueError(f"{path.name}: id {data.get('id')!r} does not match the file name")
    missing = [key for key in required if _get(data, key) is None]
    if missing:
        raise ValueError(f"{path.name}: missing {', '.join(missing)}")
    return data


def _get(data: dict[str, Any], dotted: str) -> Any:
    node: Any = data
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def _find(folder: Path, name: str, kind: str) -> Path:
    wanted = name.strip().lower()
    for path in sorted(folder.glob("*.toml")):
        if path.stem.lower() == wanted:
            return path
    for path in sorted(folder.glob("*.toml")):
        with path.open("rb") as f:
            aliases = tomllib.load(f).get("aliases", [])
        if wanted in (alias.lower() for alias in aliases):
            return path
    known = ", ".join(p.stem for p in sorted(folder.glob("*.toml")))
    raise KeyError(f"no {kind} named {name!r}; known: {known}")


def list_instruments() -> list[str]:
    """Return the ids of the instruments that have a settings file."""
    return sorted(p.stem for p in INSTRUMENTS_DIR.glob("*.toml"))


def list_cameras() -> list[str]:
    """Return the ids of the cameras that have a settings file."""
    return sorted(p.stem for p in CAMERAS_DIR.glob("*.toml"))


_INSTRUMENT_KEYS = (
    "id",
    "name",
    "cameras",
    "drawings",
    "echelle.grooves_per_mm",
    "echelle.blaze_deg",
    "imaging.focal_length_mm",
)

_CAMERA_KEYS = ("id", "name", "maker", "model", "width_px", "height_px", "pixel_size_um", "reader")


def load_instrument(name: str) -> Instrument:
    """Return the instrument with id or alias *name*."""
    data = _read(_find(INSTRUMENTS_DIR, name, "instrument"), _INSTRUMENT_KEYS)
    return Instrument(
        id=data["id"],
        name=data["name"],
        cameras=tuple(data["cameras"]),
        drawings=tuple(data["drawings"]),
        grooves_per_mm=float(data["echelle"]["grooves_per_mm"]),
        blaze_deg=float(data["echelle"]["blaze_deg"]),
        focal_length_mm=float(data["imaging"]["focal_length_mm"]),
        settings=data,
    )


def load_camera(name: str) -> Camera:
    """Return the camera with id or alias *name*."""
    data = _read(_find(CAMERAS_DIR, name, "camera"), _CAMERA_KEYS)
    return Camera(
        id=data["id"],
        name=data["name"],
        maker=data["maker"],
        model=data["model"],
        width_px=int(data["width_px"]),
        height_px=int(data["height_px"]),
        pixel_size_um=float(data["pixel_size_um"]),
        reader=data["reader"],
        settings=data,
    )


def drawing_path(name: str) -> Path:
    """Return the path of drawing *name* (a file name in ``data/drawings``)."""
    path = DRAWINGS_DIR / name
    if path.parent != DRAWINGS_DIR or not path.is_file():
        known = ", ".join(p.name for p in sorted(DRAWINGS_DIR.glob("*.svg")))
        raise FileNotFoundError(f"no drawing named {name!r}; known: {known}")
    return path
