"""Compare home spectrometer configurations and optionally save the ray diagram."""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass, replace
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from echelle_optics import SingleOrderSpectrometer, load_instrument
from echelle_optics.single_order import slit_fraction


@dataclass
class Trial:
    model: SingleOrderSpectrometer
    band_nm: tuple[float, float]
    width_fraction: float
    edge_fraction: float
    slit_nm: float


def compare(
    model: SingleOrderSpectrometer, band: tuple[float, float], na: float, slit: float
) -> Trial:
    lo, hi = model.detector_band_nm()
    blue, red = band
    # Only the intersection is recorded. Pixels occupied and wavelengths lost
    # describe different things when the spectrum is wider than the detector.
    left, right = max(lo, blue), min(hi, red)
    fill = 0.0
    if left < right:
        fill = (model.image_x_mm(right) - model.image_x_mm(left)) / model.detector.width_mm
    edge = 0.0
    if lo <= blue and red <= hi:
        edge = min(model.pupil_fraction(w, na) for w in band)
    width = model.slit_image_px(model.center_nm, slit) * model.dispersion_nm_per_px(model.center_nm)
    return Trial(model, (lo, hi), fill, edge, width)


def run_study() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--drawing", type=Path, help="write the optical plan and pupil curves")
    args = parser.parse_args()
    record = load_instrument("takumar-50")
    model = record.spectrometer()
    assert isinstance(model, SingleOrderSpectrometer)
    survey, entrance = record.settings["survey"], record.settings["entrance"]
    band = tuple(survey["band_nm"])
    na = entrance["fiber_na"]
    narrow, wide = entrance["slit_widths_um"]

    # Search a 1 nm tuning grid, retaining the setting with the brighter worst edge
    # for each ruling and arm orientation. The reference tune breaks ties.
    trials = []
    for ruling in survey["comparison_grooves_per_mm"]:
        for angle in (-abs(model.arm_separation_deg), abs(model.arm_separation_deg)):
            settings = (
                compare(
                    replace(model, grooves_per_mm=ruling, arm_separation_deg=angle, center_nm=c),
                    band,
                    na,
                    narrow,
                )
                for c in range(540, 566)
            )
            trials.append(
                max(settings, key=lambda t: (t.edge_fraction, -abs(t.model.center_nm - 550)))
            )
    print("grooves/mm  a-b deg  tune nm    chip nm   width used  worst edge  slit nm")
    for t in trials:
        lo, hi = t.band_nm
        print(
            f"{t.model.grooves_per_mm:9.0f} {t.model.arm_separation_deg:8.0f}"
            f" {t.model.center_nm:8.0f}  {lo:4.0f}-{hi:3.0f}     {t.width_fraction:6.1%}"
            f"      {t.edge_fraction:6.1%}   {t.slit_nm:6.3f}"
        )
    eligible = [
        t
        for t in trials
        if t.edge_fraction >= survey["min_pupil_fraction"]
        and t.width_fraction >= survey["min_sensor_fill"]
    ]
    if eligible:
        chosen = min(eligible, key=lambda t: t.slit_nm)
        print(
            f"Survey choice: {chosen.model.grooves_per_mm:g} grooves/mm,"
            f" {chosen.model.arm_separation_deg:+g} deg, {chosen.model.center_nm:g} nm"
        )
    else:
        print("No candidate meets both survey thresholds.")

    alpha, beta = model.arm_angles()
    diameter = 2 * model.collimator_mm * math.tan(math.asin(na))
    footprint = min(diameter / math.cos(alpha), model.ruled_width_mm)
    print(
        f"Record: incidence {math.degrees(alpha):.2f} deg, diffraction {math.degrees(beta):.2f} deg;"
        f" fiber beam {diameter:.2f} mm; illuminated ruled width {footprint:.2f} mm."
    )
    print(
        f"Central grating scale {model.center_nm / (model.grooves_per_mm * footprint):.3f} nm;"
        f" two pixels {2 * model.dispersion_nm_per_px(model.center_nm):.3f} nm."
    )
    for width in (narrow, wide):
        admitted = slit_fraction(width, entrance["fiber_core_um"])
        pixels = model.slit_image_px(model.center_nm, width)
        print(
            f"{width:g} um: {pixels:.2f} pixels, {pixels * model.dispersion_nm_per_px(model.center_nm):.3f} nm,"
            f" {admitted:.1%} of core area."
        )
    for w in (band[0], model.center_nm, band[1]):
        x = model.image_x_mm(w)
        px = (model.detector.width_px - 1) / 2 + 1000 * x / model.detector.pixel_size_um
        print(
            f"{w:g} nm: column {px:.1f}, post-slit pupil {model.pupil_fraction(w, na):.1%},"
            f" {model.dispersion_nm_per_px(w):.4f} nm/pixel"
        )
    print("Pupil sensitivity at blue / center / red:")
    for label, variation in (
        ("Both wide open", model),
        ("Collimator f/2.8", replace(model, collimator_f_number=2.8)),
        ("Camera f/2.8", replace(model, camera_f_number=2.8)),
        (
            "Camera pupil 20 mm farther",
            replace(model, camera_distance_mm=model.camera_distance_mm + 20),
        ),
    ):
        print(
            label,
            " / ".join(
                f"{variation.pupil_fraction(w, na):.0%}"
                for w in (band[0], model.center_nm, band[1])
            ),
        )
    if args.drawing:
        draw(model, trials, band, na, args.drawing)


def draw(
    model: SingleOrderSpectrometer,
    trials: list[Trial],
    band: tuple[float, float],
    na: float,
    path: Path,
) -> None:
    plt.rcParams.update({"svg.hashsalt": "takumar-50", "svg.fonttype": "none", "font.size": 10})
    fig, (plan, curves) = plt.subplots(
        1, 2, figsize=(11.5, 5.3), layout="constrained", gridspec_kw={"width_ratios": [1.05, 1]}
    )
    alpha, beta = model.arm_angles()
    axes = np.array([[math.sin(a), math.cos(a)] for a in (alpha, beta)])
    transverse = np.column_stack((axes[:, 1], -axes[:, 0]))
    col, cam = axes * np.array([[model.collimator_distance_mm], [model.camera_distance_mm]])
    slit = col + model.collimator_mm * axes[0]
    chip = cam + model.focal_length_mm * axes[1]
    ink = "#24384a"
    for center, tangent, size in (
        (col, transverse[0], model.collimator_mm / model.collimator_f_number),
        (cam, transverse[1], model.focal_length_mm / model.camera_f_number),
        (chip, transverse[1], model.detector.width_mm),
        (np.zeros(2), np.array([1, 0]), model.ruled_width_mm),
    ):
        ends = np.array([center - size / 2 * tangent, center + size / 2 * tangent])
        plan.plot(*ends.T, color=ink, lw=4, solid_capstyle="butt", zorder=5)
    radius = model.collimator_mm * math.tan(math.asin(na))
    offsets = radius * np.linspace(-0.98, 0.98, 9)
    for w, color in zip(
        (band[0], model.center_nm, band[1]), ("#3668ac", "#16816e", "#bc5039"), strict=True
    ):
        bundle = model.trace(w, offsets, 0.0)
        for u, s, k, passed in zip(
            offsets, bundle.grating_x_mm, bundle.camera_x_mm, bundle.passed, strict=True
        ):
            g = np.array([s, 0])
            plan.plot(
                *np.array([slit, col + u * transverse[0], g]).T, color="#788b94", alpha=0.23, lw=0.8
            )
            if passed:
                pts = np.array(
                    [g, cam + k * transverse[1], chip + bundle.detector_x_mm * transverse[1]]
                )
                plan.plot(*pts.T, color=color, alpha=0.67, lw=0.85)
        plan.plot([], [], color=color, label=f"{w:g} nm")
    plan.scatter(*slit, c=ink, s=18)
    for label, pos, offset in (
        ("Fiber / slit", slit, (8, -4)),
        ("Collimator", col, (-5, 12)),
        ("Grating", np.zeros(2), (0, -16)),
        ("Camera lens", cam, (17, -13)),
        ("Sensor", chip, (5, 13)),
    ):
        plan.annotate(label, pos, xytext=offset, textcoords="offset points", color=ink)
    plan.set(
        title="Optical plan · effective lens planes",
        xlabel="Grating tangent (mm)",
        ylabel="Grating normal (mm)",
        aspect="equal",
        xlim=(-45, 112),
        ylim=(-14, 165),
    )
    plan.legend(loc="upper right", frameon=False, fontsize=9)

    wavelengths = np.linspace(*band, 121)
    # Show one orientation per ruling. The 900 curve is the selected configuration.
    for t in trials:
        s = t.model
        if (s.grooves_per_mm <= model.grooves_per_mm) != (s.arm_separation_deg < 0):
            continue
        lo, hi = t.band_nm
        fraction = [100 * s.pupil_fraction(w, na) if lo <= w <= hi else 0 for w in wavelengths]
        selected = s.grooves_per_mm == model.grooves_per_mm
        curves.plot(
            wavelengths,
            fraction,
            lw=3 if selected else 1.5,
            label=f"{s.grooves_per_mm:g} gr/mm, {s.arm_separation_deg:+g}°",
        )
    curves.set(
        title="Light reaching the sensor after the slit",
        xlabel="Wavelength (nm)",
        ylabel="Fraction of the launch cone (%)",
        xlim=band,
        ylim=(-2, 106),
    )
    curves.legend(loc="lower center", ncol=2, frameon=False, fontsize=9)
    for ax in (plan, curves):
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(alpha=0.17)
        ax.set_axisbelow(True)
    fig.savefig(path, metadata={"Date": None} if path.suffix.lower() == ".svg" else {})
    plt.close(fig)


if __name__ == "__main__":
    run_study()
