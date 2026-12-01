"""Calculate the Takumar bench footprint and clearances; optionally draw a scaled plan."""

from __future__ import annotations

import argparse
import math
from dataclasses import replace
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Polygon, Rectangle
from scipy.spatial import ConvexHull

from echelle_optics import load_camera, load_instrument
from echelle_optics.single_order import FrontOpening


def frame(angle):
    """Rows are the outward arm axis and its transverse direction, in normal/tangent coordinates."""
    return np.array([[math.cos(angle), math.sin(angle)], [-math.sin(angle), math.cos(angle)]])


def box(arm, start, end, width):
    r = width / 2
    return np.array([[start, -r], [end, -r], [end, r], [start, r]]) @ arm


def gap(a, b):
    """Euclidean gap between convex plan polygons; touching or overlapping returns zero."""
    edges = np.vstack([np.roll(p, -1, axis=0) - p for p in (a, b)])
    normals = np.column_stack((-edges[:, 1], edges[:, 0]))
    pa, pb = a @ normals.T, b @ normals.T
    if np.all((pa.max(0) >= pb.min(0)) & (pb.max(0) >= pa.min(0))):
        return 0.0

    def vertex_to_edge(p, q):
        edge = np.roll(q, -1, axis=0) - q
        offset = p[:, None, :] - q
        t = np.clip(np.sum(offset * edge, axis=2) / np.sum(edge**2, axis=1), 0, 1)
        return np.linalg.norm(offset - t[:, :, None] * edge, axis=2).min()

    return float(min(vertex_to_edge(a, b), vertex_to_edge(b, a)))


def stations(model, h, camera):
    col, cam = map(frame, model.arm_angles())
    cf, im = h["collimator_front_mm"], h["camera_lens_front_mm"]
    cseat, iseat = cf + h["lens_flange_to_front_mm"], im + h["lens_flange_to_front_mm"]
    slit = cseat + h["lens_register_mm"]
    face = iseat + h["adapter_length_mm"] - h["adapter_engagement_mm"]
    rear = face + camera["length_mm"]
    w, length = h["lens_saddle_plan_mm"]
    offset = h["lens_saddle_center_from_front_mm"]
    sw, sl = h["slit_holder_plan_mm"]
    sn = slit - h["slit_holder_before_slit_mm"]
    gw, gl = h["grating_holder_plan_mm"]
    parts = {
        "Collimator": box(col, cf, cseat, h["lens_diameter_mm"]),
        "Camera lens": box(cam, im, iseat, h["lens_diameter_mm"]),
        "Slit tube": box(col, cseat, slit, h["slit_tube_diameter_mm"]),
        "Camera adapter": box(cam, iseat, face, h["adapter_diameter_mm"]),
        "Camera": box(cam, face, rear, camera["diameter_mm"]),
        "Collimator saddle": box(col, cf + offset - length / 2, cf + offset + length / 2, w),
        "Camera lens saddle": box(cam, im + offset - length / 2, im + offset + length / 2, w),
        "Slit holder": box(col, sn, sn + sl, sw),
        "Grating holder": box(frame(0), -gl, 0, gw),
        "Rear service": box(cam, rear, rear + h["rear_service_mm"], camera["diameter_mm"]),
        "Fiber take-off": box(
            col, sn + sl, sn + sl + h["fiber_service_mm"], h["slit_tube_diameter_mm"]
        ),
    }
    return parts, slit, face, rear


def beams(model, band, na, h):
    """Conservative hulls of external collimated segments, ignoring downstream clipping."""
    alpha, beta = model.arm_angles()
    col, cam = frame(alpha), frame(beta)
    radius = model.collimator_mm * math.tan(math.asin(na))
    u = np.array([-radius, radius])
    ruling = u / math.cos(alpha)
    hit = np.column_stack((np.zeros(2), ruling))
    near_col = h["collimator_front_mm"] * col[0] + u[:, None] * col[1]
    incoming = np.vstack([near_col, hit[::-1]])
    # Restrict the outgoing bundle to the ruled face. All intermediate wavelengths
    # lie between the endpoint directions in this first order.
    ruling = np.clip(ruling, -model.ruled_width_mm / 2, model.ruled_width_mm / 2)
    hit = np.column_stack((np.zeros(2), ruling))
    paths = {}
    for wavelength in (band[0], model.center_nm, band[1]):
        slope = model.image_x_mm(wavelength) / model.focal_length_mm
        k = ruling * math.cos(beta) + (h["camera_lens_front_mm"] - ruling * math.sin(beta)) * slope
        near_cam = h["camera_lens_front_mm"] * cam[0] + k[:, None] * cam[1]
        paths[wavelength] = np.vstack([hit, near_cam[::-1]])
    points = np.vstack(list(paths.values()))
    return incoming, points[ConvexHull(points).vertices], paths


def board(parts, margin):
    points = np.vstack(list(parts.values()))
    return np.array([points.min(0) - margin, points.max(0) + margin])


def draw_elevation(record, camera, path):
    """End views on the same vertical scale, with each component centered on its own axis."""
    plt.rcParams.update(
        {"svg.hashsalt": "takumar-hardware", "svg.fonttype": "none", "font.size": 9}
    )
    h = record.settings["hardware"]
    pad = h["pedestal_height_mm"]
    axis = pad + h["saddle_axis_height_mm"]
    lid = axis + camera["diameter_mm"] / 2 + h["lid_margin_mm"]
    fig, ax = plt.subplots(figsize=(9, 2.9), layout="constrained")
    ink, support = "#243e4b", "#d5dfe0"
    x_lens, x_grating, x_camera = 0, 120, 240
    ax.axhline(0, color=ink, lw=1.3)
    ax.axhline(axis, color="#688c91", lw=0.8, ls="-.")
    ax.axhline(lid, color="#738488", lw=0.8, ls=":")
    for x, w in [
        (x_lens, h["lens_saddle_plan_mm"][0]),
        (x_grating, h["grating_holder_plan_mm"][0]),
    ]:
        ax.add_patch(Rectangle((x - w / 2, 0), w, pad, facecolor=support, edgecolor=ink, lw=0.8))
    # The end profiles have different seat radii around the same axis.
    saddle_width = h["lens_saddle_plan_mm"][0]
    shoulder = pad + h["saddle_height_mm"]
    for i, diameter in enumerate(reversed(h["saddle_end_diameters_mm"])):
        r = diameter / 2
        lip = math.sqrt(r * r - (axis - shoulder) ** 2)
        xx = np.linspace(-lip, lip, 100)
        zz = axis - np.sqrt(r * r - xx * xx)
        if i == 0:
            profile = [
                (-saddle_width / 2, pad),
                (-saddle_width / 2, shoulder),
                *zip(xx, zz, strict=True),
                (saddle_width / 2, shoulder),
                (saddle_width / 2, pad),
            ]
            ax.add_patch(Polygon(profile, facecolor=support, edgecolor=ink, lw=0.9))
        else:
            ax.plot(xx, zz, color=ink, lw=0.9, ls="--")
    ax.add_patch(
        Circle((x_lens, axis), h["lens_diameter_mm"] / 2, fill=False, edgecolor="#177174", lw=1.2)
    )
    grating = record.settings["grating"]["substrate_mm"]
    ax.add_patch(
        Rectangle(
            (x_grating - grating[0] / 2, axis - grating[1] / 2),
            *grating,
            facecolor="#a3bfbd",
            edgecolor=ink,
            lw=0.9,
        )
    )
    w = h["grating_holder_plan_mm"][0]
    ax.add_patch(
        Rectangle(
            (x_grating - w / 2, pad),
            w,
            h["grating_holder_height_mm"],
            facecolor=support,
            edgecolor=ink,
            lw=0.9,
        )
    )
    ax.add_patch(
        Circle(
            (x_camera, axis), camera["diameter_mm"] / 2, facecolor="#a8d0dc", edgecolor=ink, lw=1
        )
    )
    for x, label in [
        (x_lens, "Lens and saddle"),
        (x_grating, "Grating and holder"),
        (x_camera, "Camera body"),
    ]:
        ax.text(x, -5, label, ha="center", va="top", fontsize=9, color=ink)
    ax.set(
        aspect="equal",
        xlim=(-63, 295),
        ylim=(-17, lid + 5),
        ylabel="Height above board (mm)",
        yticks=[0, pad, axis, 100, lid],
        xticks=[],
    )
    for side in ["right", "top", "bottom"]:
        ax.spines[side].set_visible(False)
    fig.savefig(path, metadata={"Date": None} if path.suffix.lower() == ".svg" else {})
    plt.close(fig)


def draw(record, camera, path):
    model, h = record.spectrometer(), record.settings["hardware"]
    na = record.settings["entrance"]["fiber_na"]
    parts, slit, face, rear = stations(model, h, camera)
    inc, _, paths = beams(model, record.settings["survey"]["band_nm"], na, h)
    col, cam = map(frame, model.arm_angles())
    plt.rcParams.update(
        {"svg.hashsalt": "takumar-hardware", "svg.fonttype": "none", "font.size": 9}
    )
    fig, (ax, stack) = plt.subplots(
        1, 2, figsize=(10.4, 6.4), layout="constrained", gridspec_kw={"width_ratios": [1.52, 1]}
    )
    mounts = ["Collimator saddle", "Camera lens saddle", "Slit holder", "Grating holder"]
    ink = "#243e4b"
    for name, poly in parts.items():
        dashed = name in mounts or name in ("Rear service", "Fiber take-off")
        fill = "#c6d9db" if name in ("Collimator", "Camera lens") else "#dce3e5"
        if name == "Camera":
            fill = "#9ac5d3"
        ax.add_patch(
            Polygon(
                poly,
                facecolor="none" if dashed else fill,
                edgecolor="#74868c" if dashed else ink,
                linestyle="--" if dashed else "-",
                lw=0.9 if dashed else 1.2,
                zorder=4 if dashed else 2,
            )
        )
    ax.add_patch(Polygon(inc, color="#c7b688", alpha=0.48))
    for poly, color in zip(paths.values(), ("#5c80c0", "#399d83", "#d97957"), strict=True):
        ax.add_patch(Polygon(poly, color=color, alpha=0.30))
    ax.add_patch(
        Polygon(
            box(
                frame(0),
                -h["grating_thickness_mm"],
                0,
                record.settings["grating"]["substrate_mm"][0],
            ),
            color=ink,
            zorder=5,
        )
    )
    sensor = face + camera["optical_backfocus_mm"]
    for basis, pos, width in [(cam, sensor, model.detector.width_mm), (col, slit, 8)]:
        pts = pos * basis[0] + np.array([[-width / 2], [width / 2]]) * basis[1]
        ax.plot(*pts.T, lw=2.8, color="#135965", zorder=6)
    for label, xy, textpos in [
        ("Ruling", (0, 0), (8, -29)),
        ("Collimator", parts["Collimator"].mean(0), (57, -58)),
        ("Slit", slit * col[0], (149, -56)),
        ("Fiber exit", parts["Fiber take-off"].mean(0), (207, 33)),
        ("Imaging lens", parts["Camera lens"].mean(0), (14, 84)),
        ("Sensor", sensor * cam[0], (58, 114)),
        ("Cooled camera", parts["Camera"].mean(0), (104, 156)),
        ("Rear access", parts["Rear service"].mean(0), (110, 187)),
    ]:
        ax.annotate(
            label,
            xy,
            xytext=textpos,
            color=ink,
            fontsize=9,
            arrowprops={"arrowstyle": "-", "color": ink, "lw": 0.7},
            zorder=7,
        )
    bounds = board(parts, h["base_edge_mm"])
    ax.add_patch(
        plt.Rectangle(
            bounds[0],
            *(bounds[1] - bounds[0]),
            fill=False,
            edgecolor="#72888b",
            lw=0.85,
            linestyle=":",
        )
    )
    ax.autoscale_view()
    ax.set(
        aspect="equal",
        xlabel="Along grating normal (mm)",
        ylabel="Along grating face (mm)",
        title="Bench plan at a common scale",
    )
    ax.grid(alpha=0.13)
    ax.set_axisbelow(True)

    # Axial stations measured outward from the imaging lens front rim.
    start = h["camera_lens_front_mm"]
    seat = h["lens_flange_to_front_mm"]
    landmarks = [
        (0, "Front rim"),
        (model.camera_distance_mm - start, "Pupil (assumed)"),
        (seat, "Lens flange"),
        (face - start, "Camera face"),
        (sensor - start, "Optical sensor datum"),
        (rear - start, "Camera rear"),
    ]
    for low, high, width, color in [
        (0, seat, h["lens_diameter_mm"], "#c6d9db"),
        (seat, face - start, h["adapter_diameter_mm"], "#dce3e5"),
        (face - start, rear - start, camera["diameter_mm"], "#9ac5d3"),
    ]:
        stack.add_patch(
            plt.Rectangle(
                (-width / 2, low), width, high - low, facecolor=color, edgecolor=ink, lw=1
            )
        )
    for z, label in landmarks:
        stack.plot(
            [-15, 47], [z, z], color=ink, lw=0.7, linestyle=":" if "assumed" in label else "-"
        )
        stack.text(50, z, f"{z:g}  {label}", va="center", fontsize=9, color=ink)
    stack.set(
        xlim=(-48, 177),
        ylim=(rear - start + 12, -16),
        aspect="equal",
        title="Camera arm · axial stations (mm)",
    )
    stack.axis("off")
    fig.savefig(path, metadata={"Date": None} if path.suffix.lower() == ".svg" else {})
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--drawing", type=Path)
    parser.add_argument("--elevation", type=Path)
    args = parser.parse_args()
    rec = load_instrument("takumar-50")
    model, h = rec.spectrometer(), rec.settings["hardware"]
    camera = load_camera(rec.default_camera).settings
    band = rec.settings["survey"]["band_nm"]
    na = rec.settings["entrance"]["fiber_na"]
    parts, slit, face, rear = stations(model, h, camera)
    inc, out, _ = beams(model, band, na, h)
    ca = ["Camera lens", "Camera lens saddle", "Camera adapter", "Camera"]
    co = ["Collimator", "Collimator saddle", "Slit tube", "Slit holder"]
    print(
        "Closest cross-arm parts (mm):",
        min((gap(parts[i], parts[j]), i, j) for i in ca for j in co),
    )
    print("Barrel gap (mm):", gap(parts["Collimator"], parts["Camera lens"]))
    print(
        "Opposite hardware to free beams (mm):",
        min((gap(inc, parts[i]), i) for i in ca),
        min((gap(out, parts[j]), j) for j in co),
    )
    bounds = board(parts, h["base_edge_mm"])
    print("Board with service and margins (mm):", bounds[1] - bounds[0])
    axis = h["pedestal_height_mm"] + h["saddle_axis_height_mm"]
    print(
        "Optical axis and minimum lid height above base (mm):",
        axis,
        axis + camera["diameter_mm"] / 2 + h["lid_margin_mm"],
    )
    print(
        "Grating lower edge above archived holder top (mm):",
        h["saddle_axis_height_mm"]
        - rec.settings["grating"]["substrate_mm"][1] / 2
        - h["grating_holder_height_mm"],
    )
    print("Slit, camera face, camera rear (arm stations, mm):", slit, face, rear)
    print("Rim station / beam clearance (mm) / accepted cone at each band edge")
    for shift in [-5.0, 0.0, 3.0, 5.0]:
        station = h["camera_lens_front_mm"] + shift
        moved = replace(model, camera_distance_mm=model.camera_distance_mm + shift)
        moved_parts = stations(moved, dict(h, camera_lens_front_mm=station), camera)[0]
        print(
            station,
            round(gap(inc, moved_parts["Camera lens"]), 2),
            [round(moved.pupil_fraction(w, na), 3) for w in band],
        )
    for recess in [
        h["pupil_recess_range_mm"][0],
        model.camera_front.recess_mm,
        h["pupil_recess_range_mm"][1],
    ]:
        m = replace(
            model,
            camera_distance_mm=h["camera_lens_front_mm"] + recess,
            camera_front=FrontOpening(recess, h["front_clear_diameter_mm"]),
        )
        print(
            f"Pupil {recess:g} mm inside fixed front:",
            [round(m.pupil_fraction(w, na), 3) for w in band],
        )
    if args.drawing:
        draw(rec, camera, args.drawing)
    if args.elevation:
        draw_elevation(rec, camera, args.elevation)


if __name__ == "__main__":
    main()
