"""Independent checks of the fixed-arm model and its catalog entry points."""

import math
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from echelle_optics import CatalogDesign, SingleOrderSpectrometer, load_camera, load_instrument
from echelle_optics.single_order import FrontOpening, slit_fraction


@pytest.fixture
def spec():
    model = load_instrument("Hermes Takumar").spectrometer()
    assert isinstance(model, SingleOrderSpectrometer)
    return model


def test_catalog_only_family_needs_no_grating(tmp_path, monkeypatch):
    from echelle_optics import instruments

    (tmp_path / "prism").mkdir()
    (tmp_path / "prism" / "prism.toml").write_text(
        'schema=1\nid="prism"\nname="Prism demonstrator"\nfamily="prism"\n'
        'model="catalog-only"\ncameras=[]\ndrawings=[]\n[[source]]\ncite="Fixture"\n'
    )
    monkeypatch.setattr(instruments, "INSTRUMENTS_DIR", tmp_path)
    record = load_instrument("prism")
    assert isinstance(record, CatalogDesign)
    assert record.family == "prism"
    with pytest.raises(NotImplementedError, match="catalog-only"):
        record.spectrometer()


def test_center_and_detector_edges(spec):
    alpha, beta = spec.arm_angles()
    assert math.degrees(alpha - beta) == pytest.approx(-45)
    assert math.sin(alpha) + math.sin(beta) == pytest.approx(spec.center_nm * 900e-6)
    assert spec.image_x_mm(spec.center_nm) == pytest.approx(0)
    lo, hi = spec.detector_band_nm()
    assert spec.image_x_mm(lo) == pytest.approx(-spec.detector.width_mm / 2)
    assert spec.image_x_mm(hi) == pytest.approx(spec.detector.width_mm / 2)


@pytest.mark.parametrize("w", [400, 553, 700])
def test_dispersion_and_anamorphic_slit_width(spec, w):
    dx_per_nm = (spec.image_x_mm(w + 0.01) - spec.image_x_mm(w - 0.01)) / 0.02
    assert spec.dispersion_nm_per_px(w) == pytest.approx(0.00376 / dx_per_nm, rel=1e-8)
    slit_nm = spec.slit_image_px(w, 25) * spec.dispersion_nm_per_px(w)
    expected = 1e6 / spec.grooves_per_mm * math.cos(spec.arm_angles()[0]) * 0.025 / 50
    assert slit_nm == pytest.approx(expected, rel=1e-6)


def test_ray_intersections_and_apertures(spec):
    alpha, beta = spec.arm_angles()
    rays = spec.trace(spec.center_nm, [0, 10, 15, 0], [0, 0, 0, 14])
    np.testing.assert_allclose(
        rays.grating_x_mm, np.array([0, 10, 15, 0]) / math.cos(alpha), atol=1e-12
    )
    np.testing.assert_allclose(rays.camera_x_mm, rays.grating_x_mm * math.cos(beta), atol=1e-12)
    assert rays.passed.tolist() == [True, True, False, False]
    assert not spec.trace(800, [0], [0]).passed[0]
    assert not replace(spec, camera_f_number=5.6).trace(spec.center_nm, [10], [0]).passed[0]
    assert not replace(spec, collimator_f_number=5.6).trace(spec.center_nm, [10], [0]).passed[0]


def test_filled_uniform_radiance_cone(spec):
    # Isolate the circular collimator. In air the admitted fraction is NA_stop²/NA_fiber².
    m = replace(
        spec, collimator_f_number=4, camera_f_number=0.5, ruled_height_mm=100, ruled_width_mm=100
    )
    na_stop = math.sin(math.atan(1 / 8))
    assert m.pupil_fraction(m.center_nm, 0.22) == pytest.approx((na_stop / 0.22) ** 2, abs=1 / 8192)
    assert spec.pupil_fraction(700, 0.22) == pytest.approx(
        spec.pupil_fraction(700, 0.22, rays=32768), abs=0.003
    )
    assert slit_fraction(100, 100) == 1
    assert slit_fraction(50, 100) == pytest.approx(1 / 3 + math.sqrt(3) / (2 * math.pi))


def test_front_openings_are_field_dependent(spec):
    # An axial ray pair crosses a narrow camera rim before it reaches the camera pupil.
    m = replace(spec, camera_front=FrontOpening(18, 20))
    assert m.trace(700, [0, 4], [0, 0]).passed.tolist() == [True, False]
    assert replace(m, camera_front=None).trace(700, [0, 4], [0, 0]).passed.all()
    assert m.trace(553, [0, 4], [0, 0]).passed.all()
    m = replace(spec, collimator_front=FrontOpening(18, 10))
    assert m.trace(553, [0, 6], [0, 0]).passed.tolist() == [True, False]
    with pytest.raises(ValueError, match="Front rim"):
        replace(spec, camera_front=FrontOpening(spec.camera_distance_mm, 42))


def test_bench_plan_and_adapter_registration(spec, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "instruments/takumar-50"))
    from hardware import beams, board, box, frame, gap, stations

    record = load_instrument("takumar-50")
    h = record.settings["hardware"]
    camera = load_camera(record.default_camera).settings
    parts, slit, face, rear = stations(spec, h, camera)
    assert slit == pytest.approx(185.46)
    assert face == pytest.approx(52 + 43 + 37 - 9)
    assert rear - face == pytest.approx(107.1)
    bounds = board(parts, h["base_edge_mm"])
    np.testing.assert_allclose(bounds[1] - bounds[0], [262.53, 270.80], atol=0.01)
    incoming, _, _ = beams(spec, [400, 700], 0.22, h)
    assert gap(incoming, parts["Camera lens"]) == pytest.approx(3.573, abs=0.01)
    assert gap(parts["Camera lens saddle"], parts["Collimator"]) == pytest.approx(11.669, abs=0.01)
    for contact in [box(frame(0), 2, 4, 2), box(frame(math.pi / 2), -1, 1, 1)]:
        assert gap(box(frame(0), -2, 2, 2), contact) == 0


def test_invalid_geometry_does_not_generate_a_spectrum(spec):
    with pytest.raises(ValueError, match="first-order solution"):
        replace(spec, grooves_per_mm=5000)
    with pytest.raises(ValueError, match="propagating"):
        spec.image_x_mm(2000)
    with pytest.raises(ValueError, match="fiber NA"):
        spec.pupil_fraction(500, 1.0)
