"""The instrument and camera settings files and their loader."""

from __future__ import annotations

import re

import pytest

from echelle_optics import (
    Camera,
    CatalogDesign,
    central_wavelength_nm,
    drawing_path,
    lhd_cmos_echelle,
    list_cameras,
    list_instruments,
    load_camera,
    load_instrument,
)
from echelle_optics.instruments import DRAWINGS_DIR

INSTRUMENTS = ["fujii-compact", "nifs-black", "raman", "takumar-50", "three-lens", "two-lens"]
CAMERAS = [
    "andor-dv435",
    "andor-zyla-5.5",
    "orca-flash4",
    "orca-flash4-v2",
    "orca-quest",
    "touptek-atr2600m",
]


def test_the_lab_instruments_and_cameras_are_listed():
    assert list_instruments() == INSTRUMENTS
    assert list_cameras() == CAMERAS


@pytest.mark.parametrize("name", INSTRUMENTS)
def test_every_instrument_loads_with_known_cameras_and_drawings(name):
    inst = load_instrument(name)
    assert inst.id == name
    if not isinstance(inst, CatalogDesign):
        assert inst.grooves_per_mm > 0 and 0 < inst.blaze_deg < 90
        assert inst.focal_length_mm > 0
    for cam in inst.cameras:
        assert cam in CAMERAS
    for path in inst.drawing_paths():
        assert path.is_file()
    assert inst.settings["source"], "every instrument names its sources"
    if inst.orders is not None:
        first, last = inst.orders
        assert first <= last


@pytest.mark.parametrize("name", CAMERAS)
def test_every_camera_loads_and_names_its_sources(name):
    cam = load_camera(name)
    assert cam.id == name
    det = cam.detector()
    assert det.width_px == cam.width_px and det.pixel_size_um == cam.pixel_size_um
    assert cam.settings["source"]


def test_the_nifs_echelle_from_its_file_is_lhd_cmos_echelle():
    built = load_instrument("nifs-black").spectrometer()
    assert built == lhd_cmos_echelle()


def test_the_nifs_echelle_camera_is_the_zyla_5_5():
    nifs = load_instrument("nifs-black")
    assert nifs.default_camera == "andor-zyla-5.5"
    assert load_camera("andor-zyla-5.5").settings["sif_detector_type"] == "ZYLA-5.5-CL10-S-S"


def test_the_raman_echelle_images_with_its_105_mm_lens_on_the_v2():
    raman = load_instrument("raman")
    spec = raman.spectrometer()
    assert spec.focal_length_mm == 105.0
    assert spec.detector == load_camera("orca-flash4-v2").detector()
    assert raman.orders == (40, 83)
    table = spec.order_table(*raman.orders)
    assert len(table) == 44


def test_any_camera_can_be_put_on_an_instrument():
    spec = load_instrument("fujii-compact").spectrometer("orca-flash4-v2")
    assert spec.detector.width_px == 2048
    own = Camera("test", "test", "x", "x", 100, 50, 10.0, "tiff")
    assert load_instrument("raman").spectrometer(own).detector.height_px == 50


def test_fujii_order_times_wavelength_matches_its_note():
    # The file notes m * lambda = 56 840 nm for this echelle (31.6 gr/mm, 63.9 deg).
    fujii = load_instrument("fujii-compact")
    first, last = fujii.orders
    for m in range(first, last + 1):
        assert m * central_wavelength_nm(m, fujii.grooves_per_mm, fujii.blaze_deg) == (
            pytest.approx(56840, abs=5)
        )


def test_aliases_find_the_instrument_ignoring_case():
    assert load_instrument("Black").id == "nifs-black"
    assert load_instrument("fujii").id == "fujii-compact"
    assert load_instrument("Kurosawa-Hayashi Raman echelle").id == "raman"


def test_an_unknown_name_says_what_is_known():
    with pytest.raises(KeyError, match="raman"):
        load_instrument("no-such-echelle")
    with pytest.raises(KeyError, match="orca-quest"):
        load_camera("no-such-camera")


def test_an_unknown_drawing_says_what_is_known():
    with pytest.raises(FileNotFoundError, match="nifs-echelle-plan.svg"):
        drawing_path("nothing.svg")
    with pytest.raises(FileNotFoundError):
        drawing_path("../instruments/raman.toml")


def test_open_questions_are_kept():
    topics = {q["topic"] for q in load_instrument("raman").open_questions}
    assert {"beams", "prism", "camera"} <= topics


@pytest.mark.parametrize(
    "path", sorted(DRAWINGS_DIR.glob("*/drawings/*.svg")), ids=lambda p: p.name
)
def test_drawings_are_svg_without_machine_paths(path):
    text = path.read_text(encoding="utf-8")
    assert "<svg" in text
    assert not re.search(r"(?<![A-Za-z])[A-Za-z]:[\\/]|/Users/|/home/|\\\\[0-9]", text)


def test_every_drawing_belongs_to_an_instrument():
    used = {d for name in INSTRUMENTS for d in load_instrument(name).drawings}
    paths = list(DRAWINGS_DIR.glob("*/drawings/*.svg"))
    assert used == {p.name for p in paths}
    assert len(paths) == len(used), "drawing_path(name) needs unique SVG names"
    for name in INSTRUMENTS:
        assert all(p.parent.parent.name == name for p in load_instrument(name).drawing_paths())
