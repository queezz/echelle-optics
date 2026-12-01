"""In-plane, first-order reflection spectrograph with ideal lenses and finite pupils.

The grating is at the origin. Both arm angles point away from it, measured from
the normal toward the same tangent. Positive detector x follows increasing wavelength.
Distances to the grating refer to effective lens planes.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray

from .detector import Detector
from .grating import groove_spacing_nm


@dataclass
class RayBundle:
    """Dispersion-plane intersections in mm, plus a mask for each ray's full path."""

    collimator_x_mm: NDArray[np.float64]
    grating_x_mm: NDArray[np.float64]
    camera_x_mm: NDArray[np.float64]
    detector_x_mm: float
    passed: NDArray[np.bool_]


@dataclass(frozen=True)
class FrontOpening:
    """Circular clear rim, located toward the grating from the effective pupil."""

    recess_mm: float
    diameter_mm: float

    def __post_init__(self) -> None:
        if not (
            math.isfinite(self.recess_mm)
            and self.recess_mm >= 0
            and math.isfinite(self.diameter_mm)
            and self.diameter_mm > 0
        ):
            raise ValueError("Front opening requires a nonnegative recess and a positive diameter")


@dataclass(frozen=True)
class SingleOrderSpectrometer:
    """Fixed-arm grating spectrometer. All apertures are clear optical apertures."""

    detector: Detector
    grooves_per_mm: float
    center_nm: float
    arm_separation_deg: float  # signed alpha - beta_center
    collimator_mm: float
    focal_length_mm: float
    collimator_f_number: float
    camera_f_number: float
    collimator_distance_mm: float
    camera_distance_mm: float
    ruled_width_mm: float
    ruled_height_mm: float
    collimator_front: FrontOpening | None = None
    camera_front: FrontOpening | None = None

    def __post_init__(self) -> None:
        sizes = (
            self.grooves_per_mm,
            self.center_nm,
            self.collimator_mm,
            self.focal_length_mm,
            self.collimator_f_number,
            self.camera_f_number,
            self.collimator_distance_mm,
            self.camera_distance_mm,
            self.ruled_width_mm,
            self.ruled_height_mm,
            self.detector.pixel_size_um,
            self.detector.width_px,
            self.detector.height_px,
        )
        if any(not math.isfinite(v) or v <= 0 for v in sizes):
            raise ValueError(
                "Lengths, groove density, f-numbers and detector dimensions must be positive"
            )
        if not abs(self.arm_separation_deg) < 180:
            raise ValueError("Arm separation must lie between -180 and 180 degrees")
        for rim, distance in (
            (self.collimator_front, self.collimator_distance_mm),
            (self.camera_front, self.camera_distance_mm),
        ):
            if rim is not None and rim.recess_mm >= distance:
                raise ValueError("Front rim must lie between the pupil and grating or at the pupil")
        self.arm_angles()  # validate the central diffracted order

    def arm_angles(self) -> tuple[float, float]:
        """Return incidence and central diffraction angles (radians)."""
        half = math.radians(self.arm_separation_deg / 2)
        arg = self.center_nm / (2 * groove_spacing_nm(self.grooves_per_mm) * math.cos(half))
        if arg >= 1:
            raise ValueError("No first-order solution for this wavelength and arm separation")
        mean = math.asin(arg)
        if mean + abs(half) >= math.pi / 2:
            raise ValueError("An arm would lie behind the grating")
        return mean + half, mean - half

    def _beta(self, wavelength_nm: float, incidence: float) -> float:
        if not abs(incidence) < math.pi / 2:
            raise ValueError("Incident beam points away from the grating")
        arg = wavelength_nm / groove_spacing_nm(self.grooves_per_mm) - math.sin(incidence)
        if not wavelength_nm > 0 or not -1 < arg < 1:
            raise ValueError("No propagating first order at this wavelength and incidence")
        beta = math.asin(arg)
        if abs(beta - self.arm_angles()[1]) >= math.pi / 2:
            raise ValueError("Diffracted ray points away from the camera plane")
        return beta

    def image_x_mm(self, wavelength_nm: float, slit_x_mm: float = 0.0) -> float:
        """Signed focal-plane coordinate of a slit point at one wavelength."""
        alpha, beta0 = self.arm_angles()
        incidence = alpha + math.atan(slit_x_mm / self.collimator_mm)
        beta = self._beta(wavelength_nm, incidence)
        return self.focal_length_mm * math.tan(beta - beta0)

    def detector_band_nm(self) -> tuple[float, float]:
        """First-order wavelengths mapped onto the active detector, before vignetting."""
        alpha, beta0 = self.arm_angles()
        field = math.atan(self.detector.width_mm / (2 * self.focal_length_mm))
        spacing = groove_spacing_nm(self.grooves_per_mm)
        return (
            max(0.0, spacing * (math.sin(alpha) + math.sin(max(-math.pi / 2, beta0 - field)))),
            spacing * (math.sin(alpha) + math.sin(min(math.pi / 2, beta0 + field))),
        )

    def dispersion_nm_per_px(self, wavelength_nm: float) -> float:
        """Local wavelength increment per pixel, including the flat focal plane."""
        alpha, beta0 = self.arm_angles()
        beta = self._beta(wavelength_nm, alpha)
        dx_mm = self.detector.pixel_size_um * 1e-3
        return (
            groove_spacing_nm(self.grooves_per_mm)
            * math.cos(beta)
            * math.cos(beta - beta0) ** 2
            * dx_mm
            / self.focal_length_mm
        )

    def slit_image_px(self, wavelength_nm: float, slit_width_um: float) -> float:
        """Projected full slit width along dispersion before lens blur."""
        if not slit_width_um > 0:
            raise ValueError("Slit width must be positive")
        half = slit_width_um / 2000
        width = self.image_x_mm(wavelength_nm, -half) - self.image_x_mm(wavelength_nm, half)
        return width * 1000 / self.detector.pixel_size_um

    def trace(
        self,
        wavelength_nm: float,
        pupil_x_mm: ArrayLike,
        pupil_y_mm: ArrayLike,
        slit_x_mm: float = 0.0,
    ) -> RayBundle:
        """Trace rays from a point on the slit midline through the grating and camera.

        Pupil coordinates are intercepts in the collimator plane, relative to its
        axis. y is parallel to the grooves. The pass mask includes the detector.
        """
        u, v = np.broadcast_arrays(np.asarray(pupil_x_mm, float), np.asarray(pupil_y_mm, float))
        alpha, beta0 = self.arm_angles()
        incidence = alpha + math.atan(slit_x_mm / self.collimator_mm)
        beta = self._beta(wavelength_nm, incidence)
        field = beta - beta0
        # Intersect the collimated rays with the grating, then the tilted camera pupil.
        z_col = self.collimator_distance_mm * math.cos(alpha) - u * math.sin(alpha)
        s = (
            u * math.cos(alpha)
            + self.collimator_distance_mm * math.sin(alpha)
            - z_col * math.tan(incidence)
        )
        z_cam = self.camera_distance_mm - s * math.sin(beta0)
        cam = s * math.cos(beta0) + z_cam * math.tan(field)
        image = self.focal_length_mm * math.tan(field)
        passed = (
            (z_col > 0)
            & (z_cam > 0)
            & (np.hypot(u, v) <= self.collimator_mm / (2 * self.collimator_f_number))
            & (np.abs(s) <= self.ruled_width_mm / 2)
            & (np.abs(v) <= self.ruled_height_mm / 2)
            & (np.hypot(cam, v) <= self.focal_length_mm / (2 * self.camera_f_number))
            & (abs(image) <= self.detector.width_mm / 2)
        )
        if self.collimator_front is not None:
            rim = self.collimator_front
            tilt = incidence - alpha
            front_x = u - rim.recess_mm * math.tan(tilt)
            rim_to_grating = z_col - rim.recess_mm * math.cos(incidence) / math.cos(tilt)
            passed &= (rim_to_grating >= 0) & (np.hypot(front_x, v) <= rim.diameter_mm / 2)
        if self.camera_front is not None:
            rim = self.camera_front
            front_x = cam - rim.recess_mm * math.tan(field)
            passed &= (z_cam >= rim.recess_mm) & (np.hypot(front_x, v) <= rim.diameter_mm / 2)
        return RayBundle(u, s, cam, image, passed)

    def pupil_fraction(self, wavelength_nm: float, fiber_na: float, rays: int = 8192) -> float:
        """Fraction of the axial fiber cone reaching the chip, for uniform radiance in air."""
        if not 0 < fiber_na < 1 or rays < 1:
            raise ValueError("Require 0 < fiber NA < 1 and a positive ray count")
        # Equal area in direction-cosine space integrates cos(theta) dOmega.
        i = np.arange(rays)
        sin_theta = fiber_na * np.sqrt((i + 0.5) / rays)
        r = self.collimator_mm * sin_theta / np.sqrt(1 - sin_theta**2)
        phi = i * (math.pi * (3 - math.sqrt(5)))
        bundle = self.trace(wavelength_nm, r * np.cos(phi), r * np.sin(phi))
        return float(np.mean(bundle.passed))


def slit_fraction(slit_width_um: float, core_um: float) -> float:
    """Area fraction of a uniform circular core behind a centered, full-height slit."""
    if not slit_width_um > 0 or not core_um > 0:
        raise ValueError("Slit and core diameters must be positive")
    q = min(slit_width_um / core_um, 1.0)
    return 2 / math.pi * (math.asin(q) + q * math.sqrt(1 - q**2))
