"""Spectrometer designs and cameras, read from settings files.

Each instrument has a folder with its TOML record and SVG drawings. Shared camera
records live in the package's ``data/cameras/`` directory.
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
from .single_order import FrontOpening, SingleOrderSpectrometer
from .spectrometer import EchelleSpectrometer

__all__ = [
    "Camera",
    "CatalogDesign",
    "Instrument",
    "SingleOrderInstrument",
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
INSTRUMENTS_DIR = Path(__file__).parent / "design_data"  # wheel
if not INSTRUMENTS_DIR.is_dir():
    INSTRUMENTS_DIR = Path(__file__).resolve().parents[2] / "instruments"  # source checkout
CAMERAS_DIR = DATA_DIR / "cameras"
DRAWINGS_DIR = INSTRUMENTS_DIR  # each instrument owns its drawings/ subdirectory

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


class _SettingsAccess:
    """Concrete records keep their family-specific settings in their constructors."""

    settings: dict[str, Any]


@dataclass(frozen=True)
class _Identity(_SettingsAccess):
    id: str
    name: str
    cameras: tuple[str, ...]
    drawings: tuple[str, ...]

    @property
    def family(self) -> str:
        """Optical family; the original version-1 files describe echelles."""
        return self.settings.get("family", "echelle")

    @property
    def default_camera(self) -> str | None:
        """Id of the first camera in the record (mounted or proposed)."""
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

    def _detector(self, camera: str | Camera | None) -> Detector:
        if camera is None:
            if self.default_camera is None:
                raise ValueError(f"instrument {self.id!r} records no camera; pass one")
            camera = self.default_camera
        cam = camera if isinstance(camera, Camera) else load_camera(camera)
        return cam.detector()

    def drawing_paths(self) -> list[Path]:
        """Return the paths of this instrument's drawings."""
        return [drawing_path(name) for name in self.drawings]


@dataclass(frozen=True)
class CatalogDesign(_Identity):
    """Source-backed design of any family awaiting an optical model."""

    settings: dict[str, Any] = field(repr=False)

    def spectrometer(self, camera: str | Camera | None = None) -> None:
        """Report that this record has no implemented numerical model."""
        raise NotImplementedError(f"{self.id!r} is a catalog-only {self.family} design")


@dataclass(frozen=True)
class _GratingInstrument(_Identity):
    grooves_per_mm: float
    blaze_deg: float
    focal_length_mm: float
    settings: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)


@dataclass(frozen=True)
class Instrument(_GratingInstrument):
    """A cross-dispersed echelle instrument."""

    def grating(self) -> EchelleGrating:
        """Return the echelle grating."""
        return EchelleGrating(grooves_per_mm=self.grooves_per_mm, blaze_deg=self.blaze_deg)

    def spectrometer(self, camera: str | Camera | None = None) -> EchelleSpectrometer:
        """Build the echelle with its default camera or a supplied replacement."""
        return EchelleSpectrometer(
            grating=self.grating(),
            detector=self._detector(camera),
            focal_length_mm=self.focal_length_mm,
        )


@dataclass(frozen=True)
class SingleOrderInstrument(_GratingInstrument):
    """A first-order plane-reflection grating instrument."""

    def spectrometer(self, camera: str | Camera | None = None) -> SingleOrderSpectrometer:
        """Build the fixed-arm ray model with the selected detector."""
        s = self.settings
        hardware = s.get("hardware", {})
        front_openings = {}
        if "front_clear_diameter_mm" in hardware:
            for arm, station in (
                ("collimator", "collimator_front_mm"),
                ("camera", "camera_lens_front_mm"),
            ):
                depth = s["layout"][f"{arm}_distance_mm"] - hardware[station]
                front_openings[f"{arm}_front"] = FrontOpening(
                    depth, hardware["front_clear_diameter_mm"]
                )
        return SingleOrderSpectrometer(
            detector=self._detector(camera),
            grooves_per_mm=self.grooves_per_mm,
            center_nm=s["layout"]["center_nm"],
            arm_separation_deg=s["layout"]["arm_separation_deg"],
            collimator_mm=s["collimator"]["focal_length_mm"],
            focal_length_mm=self.focal_length_mm,
            collimator_f_number=s["collimator"]["f_number"],
            camera_f_number=s["imaging"]["f_number"],
            collimator_distance_mm=s["layout"]["collimator_distance_mm"],
            camera_distance_mm=s["layout"]["camera_distance_mm"],
            ruled_width_mm=s["grating"]["ruled_width_mm"],
            ruled_height_mm=s["grating"]["ruled_height_mm"],
            **front_openings,
        )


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
    _require(path, data, required)
    return data


def _require(path: Path, data: dict[str, Any], required: tuple[str, ...]) -> None:
    missing = [key for key in required if _get(data, key) is None]
    if missing:
        raise ValueError(f"{path.name}: missing {', '.join(missing)}")


def _get(data: dict[str, Any], dotted: str) -> Any:
    node: Any = data
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def _find(paths: list[Path], name: str, kind: str) -> Path:
    wanted = name.strip().lower()
    for path in paths:
        if path.stem.lower() == wanted:
            return path
    for path in paths:
        with path.open("rb") as f:
            aliases = tomllib.load(f).get("aliases", [])
        if wanted in (alias.lower() for alias in aliases):
            return path
    known = ", ".join(p.stem for p in paths)
    raise KeyError(f"no {kind} named {name!r}; known: {known}")


def list_instruments() -> list[str]:
    """Return the ids of the instruments that have a settings file."""
    return sorted(p.stem for p in INSTRUMENTS_DIR.glob("*/*.toml"))


def list_cameras() -> list[str]:
    """Return the ids of the cameras that have a settings file."""
    return sorted(p.stem for p in CAMERAS_DIR.glob("*.toml"))


_INSTRUMENT_KEYS = (
    "id",
    "name",
    "cameras",
    "drawings",
)

_CAMERA_KEYS = ("id", "name", "maker", "model", "width_px", "height_px", "pixel_size_um", "reader")


def load_instrument(name: str) -> Instrument | SingleOrderInstrument | CatalogDesign:
    """Return the instrument with id or alias *name*."""
    path = _find(sorted(INSTRUMENTS_DIR.glob("*/*.toml")), name, "instrument")
    data = _read(path, _INSTRUMENT_KEYS)
    family = data.get("family", "echelle")
    if data.get("model") == "catalog-only":
        _require(path, data, ("family", "source"))
        return CatalogDesign(
            data["id"], data["name"], tuple(data["cameras"]), tuple(data["drawings"]), data
        )
    record: type[Instrument] | type[SingleOrderInstrument]
    if family == "echelle":
        record = Instrument
        section = "echelle"
    elif family == "single-order":
        record = SingleOrderInstrument
        section = "grating"
        _require(
            path,
            data,
            (
                "collimator.focal_length_mm",
                "collimator.f_number",
                "imaging.f_number",
                "grating.ruled_width_mm",
                "grating.ruled_height_mm",
                "layout.center_nm",
                "layout.arm_separation_deg",
                "layout.collimator_distance_mm",
                "layout.camera_distance_mm",
            ),
        )
    else:
        raise ValueError(f"{path.name}: unknown instrument family {family!r}")
    _require(
        path, data, ("imaging.focal_length_mm", f"{section}.grooves_per_mm", f"{section}.blaze_deg")
    )
    return record(
        id=data["id"],
        name=data["name"],
        cameras=tuple(data["cameras"]),
        drawings=tuple(data["drawings"]),
        grooves_per_mm=float(data[section]["grooves_per_mm"]),
        blaze_deg=float(data[section]["blaze_deg"]),
        focal_length_mm=float(data["imaging"]["focal_length_mm"]),
        settings=data,
    )


def load_camera(name: str) -> Camera:
    """Return the camera with id or alias *name*."""
    data = _read(_find(sorted(CAMERAS_DIR.glob("*.toml")), name, "camera"), _CAMERA_KEYS)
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
    """Find a catalog drawing by its unique file name across instrument folders."""
    drawings = sorted(DRAWINGS_DIR.glob("*/drawings/*.svg"))
    for path in drawings:
        if path.name == name:
            return path
    known = ", ".join(p.name for p in drawings)
    raise FileNotFoundError(f"no drawing named {name!r}; known: {known}")
