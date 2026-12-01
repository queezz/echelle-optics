# Takumar 50 mm home spectrometer

[Download the 2026-12-01 design study (PDF)](../../releases/takumar-50/takumar-50-2026-12-01.pdf)

For a general-purpose visible spectrum, use the two Takumar 50 mm f/1.4 lenses with a
**900 grooves/mm reflection grating**, put **553 nm** at the center of the mono APS-C
sensor, and start with the **25 µm slit**. This gives 400–700 nm in one exposure,
occupying 75% of the detector width. The ideal projected slit width is 0.55 nm.
For faint continua, the 50 µm slit admits 1.93 times as much light from the reference
fiber and gives a 1.10 nm projected width. Both settings use the same grating position.

![Calculated optical plan and wavelength-dependent pupil transmission](drawings/takumar-50-trace.svg)

*This optical schematic shows the path through equivalent lens planes. Use the hardware
plan on the next page of the PDF for mounting distances. The curves integrate a filled
input cone through the rims, pupils, ruling and detector. Glass transmission, grating
efficiency and sensor QE enter separately when predicting detected counts.*

## Hardware at scale

Both lens fronts face the grating. Place the **collimator front rim 97 mm** and the
**imaging lens front rim 52 mm** from the center of the ruling, measured along their
respective axes. These stations leave **15.7 mm between the barrels**, **11.7 mm from
the imaging saddle to the collimator**, and **3.6 mm from the incoming beam to the
imaging barrel**. The last gap sets the tightest alignment tolerance.

![Scaled plan with camera, barrels, support footprints, beam paths and camera stack](drawings/takumar-50-hardware.svg)

*Solid profiles show the proposed hardware envelopes. Dashed outlines allocate the
mounts, 30 mm behind the camera and 35 mm for the fiber take-off. Beam colors mark
400, 553 and 700 nm. The dotted board includes another 10 mm per edge. Dimensions are in mm.*

| Part | Size used | Basis |
|---|---|---|
| Takumar 50 mm f/1.4, each | Ø62 × 43 at infinity | Rounded envelope. A measured SMC sample was Ø61.6 × 41.6, a seven-element Super-Takumar Ø61.4 × 39.1. Length is front rim to lens flange. |
| Cooled camera | Ø80 × 107.1 | ToupTek ATR2600M reference envelope. The home IMX571 STEP body measures Ø80 × 103. |
| Seated camera adapter | Ø45.91 × 28 exposed | Home STEP assembly. The 37 mm part engages 9 mm into the camera. |
| Slit tube and grating | Ø46 × 45.46 tube body, 25 × 25 × 6 grating | Home focal-plane tube and Newport substrate. Orient the tube lug below the axis and keep the retainer outside the 22.5 mm clear ruling. |

Lens dimensions come from direct measurements of individual copies. Confirm the two
installed versions and include protruding controls and any filters in the final fit.
[SMC sample](https://japb.net/gear/gear-review-index/ds_pentax-smc-50f14/) · [Super-Takumar sample](https://japb.net/gear/gear-review-index/ds_pentax-super-takumar-50f14-7e/) · [Camera drawing, Fig. 10](https://www.touptek-astro.com/dl_manual/ATR2600M_en.pdf) · [Grating drawing](https://www.newport.com/p/33009FL01-266R)

## Mechanical clearance and focus

**Base and enclosure.** The plan requires 262.5 × 270.8 mm including the margins shown.
Allow **270 × 280 mm of internal floor and 110 mm of clear height** as a starting point.
Use separate 10 mm pads under the mounts. On the 50 mm saddle centerline the axis is
60 mm above the floor and the Ø80 camera spans heights 20–100 mm. Measure the plugged-in
cables, fan intake and outlet, fiber bend and support feet before cutting the enclosure.
Support the cooled body on its own adjustable foot.

**Check the old prints before reusing them.** The lens saddle measures 70 × 45.6 × 42 mm.
Its circular seats at the ends measure Ø42.5 and Ø52.5. Check those against the actual
stepped barrel where the saddle contacts it. The plan places the saddle center 27 mm
behind the rim. A replacement cradle can use the same footprint. The slit holder
measures 70.5 × 18 × 70 mm. The 70 × 8 × 36.5 mm grating holder, on the same pad,
ends 1 mm below the centered substrate's lower edge. Add a height-adjustable support
and retainer. The archived 81 × 200 mm rails require their own fit check if used.

**Set focus from the mounting shoulders.** The M42 × 1 Takumar register is 45.46 mm.
The reference camera has an M42 × 0.75 interface and 17.5 mm optical backfocus. The
required shoulder spacing is 27.96 mm, within 0.04 mm of the seated STEP adapter.
With the proposed stations the slit is 185.46 mm from the grating on its arm, and the
camera face, optical sensor datum and rear are 123.0, 140.5 and 230.1 mm on theirs.
Confirm rear-element clearance and infinity focus with both actual assemblies.

| Imaging rim station | Incoming beam to barrel | Accepted cone at 400 / 700 nm |
|---|---:|---:|
| 47 mm | 0.04 mm | 86 / 88% |
| **52 mm** | **3.57 mm** | **81 / 81%** |
| 55 mm | 5.69 mm | 78 / 77% |
| 57 mm | 7.11 mm | 76 / 74% |

The table assumes a Ø42 mm clear front on each lens, an entrance pupil 18 mm behind
the imaging rim and a filled NA 0.22 fiber. At the fixed 52 mm rim station, changing
that recess to 10 or 30 mm gives **89 / 93%** or **69 / 63%**, respectively. Measure
the pupil's apparent axial position by parallax through the front and rerun the model.
Leave the imaging foot slotted along the arm for this adjustment.

![End views of the lens saddle, grating holder and camera with a shared height scale](drawings/takumar-50-elevation.svg)

*Each arm is viewed along its own axis. The Ø62 circle projects the largest barrel
diameter over the two saddle seats. The dotted line marks the proposed lid height.
The camera foot and final grating seat depend on the installed hardware.*

## What came from the home build

The December 1 Hermes drawing supplies the fiber feed, 25 and 50 µm slits, twin
Takumars, 600 grooves/mm reflection grating and cooled RisingCam mono APS-C camera.
It is the starting configuration for this study. The search thumbnails show several lens
variants. Asahi's patent illustrates a **seven-element f/1.2 example**. The installed
f/1.4 lenses' prescriptions and pupil positions are still open. [Original Hermes drawing](references/takumar-50-hermes.png) · [Asahi patent US3451745A](https://patents.google.com/patent/US3451745A/en)

The older home CAD project, **Drawings / CameraLensSpectrometer**, contains
*Takumar-to-RisingCam.ipt*, *RisingCam-IMX571.ipt*, a slit holder and lens feet.
The FITS header dated 2023-08-31 in its Spectra folder identifies a **ZWO ASI183MC
Pro**, 5496 × 3672 at 2.4 µm, with an RGGB mosaic. On that chip this same grating
setting spans about **433–661 nm**. The mono design uses the ToupTek ATR2600M as a
reference for the RisingCam, with 6224 × 4168 pixels at 3.76 µm, active area
23.40 × 15.67 mm, and a body Ø80 × 107.1 mm. The exact owned camera model, window and
flange configuration need confirmation. [ToupTek manual, Table 1 and Fig. 10](https://www.touptek-astro.com/dl_manual/ATR2600M_en.pdf)

## Which grating earns the sensor width?

I treated “all-round” as a single exposure from 400 to 700 nm. For this selection
I required at least **70% of the sensor width** for that band and **75% of the fiber
cone** admitted at each end after the slit. Among qualifying configurations I chose
the narrowest projected slit image in wavelength units. These two thresholds are
editable design preferences. They keep a high-dispersion spectrum that crops the red,
or a low-dispersion spectrum that occupies half the chip, from winning by one number.

| Ruling (grooves/mm) | Arm angle α−β₀ | Tune (nm) | Geometric chip limits (nm) | Width occupied by visible band | Cone at dimmer end | Ideal width, 25 µm slit |
|---:|---:|---:|---:|---:|---:|---:|
| 600 | −45° | 554 | 211–849 | 46% | 99% | 0.81 nm |
| **900** | **−45°** | **553** | **336–734** | **75%** | **81%** | **0.55 nm** |
| 900 | +45° | 551 | 303–806 | 59% | 76% | 0.44 nm |
| 1200 | +45° | 550 | 361–740 | 78% | 58% | 0.30 nm |
| 1800 | +45° | 550 | 423–672 | 100% | 0% | 0.16 nm |

Each row uses a 22.5 mm square clear ruling, open lenses and the same arm distances.
The calculation checks both orientations for each ruling and tunes 540–565 nm in
1 nm steps to maximize the weaker band edge. Width occupied counts only wavelengths
that land on the sensor. The 1800 configuration uses every column but misses both
400 and 700 nm. The wide mathematical limits for 600 grooves/mm do not predict UV
transmission through a camera lens.

**Grating choice.** Newport 33009FL01-266R is a 25 mm square, 900 grooves/mm
aluminum reflection grating with a 550 nm first-order Littrow blaze. Allowing 22.5 mm
clear after mounting, it passes nearly the entire central beam. The calculated beam
footprint is 22.7 mm across the grooves and 22.6 mm along them. Verify the usable ruling
and retainer opening on the actual part. At the design incidence the facet-specular
blaze estimate is near 513 nm. Absolute red/blue efficiency requires the grating's
polarization-dependent curve at the working angles. [Newport 900 grooves/mm grating](https://www.newport.com/p/33009FL01-266R) · [MKS Diffraction Grating Handbook, §§2.6–2.9 and ch. 9](https://www.newport.com/medias/sys_master/npresources/h30/h1b/9954522529822/MKS%20Diffraction%20Grating%20Handbook/MKS-Diffraction-Grating-Handbook.pdf)

Keep the Hermes 600 ruling if weak signals at the band edges matter most. For close
line pairs the 1200 ruling is the stronger option. Increasing its clear square from
22.5 to 46 mm raises its modeled edge acceptance from 58% to about 66% at the same
distances. Its 0.30 nm slit width gives more margin on the 0.5974 nm sodium D doublet
than the survey setting. [Newport grating catalog](https://www.newport-japan.jp/pdf/Plane%20Ruled%20Reflection%20Gratings_20170524.pdf) · [NIST sodium wavelengths](https://physics.nist.gov/PhysRefData/Handbook/Tables/sodiumtable3.htm)

## Optical layout and light budget

Use the rear of the collimator toward the slit and the rear of the imaging lens toward
the sensor. Aim the two lens fronts toward the center of the grating. With both lenses
focused at infinity, place the slit and the sensor at their respective image focal
planes. Orient slit height parallel to the grooves and dispersion along the long sensor
axis. In plan, the directions from the grating toward the collimator and camera are
**−6.87° and +38.13°** from the grating normal. These signs specify which arm gets
the larger diffraction angle.

| Distance or opening | Design value | Reference for assembly |
|---|---:|---|
| Slit to collimator and camera lens to sensor | 50 mm effective focal length each | Measure infinity focus from the actual mounting shoulders |
| Collimator to grating | 115 mm | Effective collimator pupil to ruling center |
| Grating to camera | 70 mm | Ruling center to effective camera pupil |
| Nominal lens pupil | 35.7 mm diameter | 50 mm / 1.4, replace with measured pupil |
| Fiber and slit | 100 µm core, NA 0.22 in air | Assumed uniform circular face, slit centered and at least one core diameter high |

The 70 mm spacing matters. Moving the camera pupil 20 mm farther away drops the
400 / 700 nm cone acceptance from **81 / 81% to 60 / 51%** as the dispersed beam
walks across the lens. At the nominal spacing, closing just the camera lens to f/2.8
gives **22 / 11%**. Keep both irises open for the initial alignment. Check line width
and relative counts together if stopping down improves focus. Confirm that the
barrels, adapter, mount and baffles clear the edge rays before fixing the rails.
The optical distances in the table locate effective planes, so barrel-to-barrel
distances require pupil measurements.

| Slit | Fraction of light leaving a uniform 100 µm core admitted by slit | Geometric fraction of fiber output at 400 / 553 / 700 nm | Projected width at center | Slit-limited resolving power at 553 nm |
|---|---:|---:|---:|---:|
| 25 µm | 31.5% | 26 / 31 / 26% | 8.4 px · 0.55 nm | ~1000 |
| 50 µm | 60.9% | 49 / 61 / 49% | 16.8 px · 1.10 nm | ~500 |

The percentages start at the fiber exit. Converting them to photoelectrons requires
source coupling, lens and window transmission, grating efficiency and detector QE.
Changing the assumed launch NA from 0.22 to 0.12 passes the full narrower cone at both
ends. A filled NA 0.30 cone gives about 50% at each end. Which fraction applies is a
property of the illuminated fiber and its feed.

## Detector mapping and resolution

| Wavelength | Column, zero-based | Dispersion | 25 µm slit image |
|---:|---:|---:|---:|
| 400 nm | 896 | 0.0713 nm/px | 7.7 px |
| 553 nm | 3111.5 | 0.0657 nm/px | 8.4 px |
| 700 nm | 5561 | 0.0535 nm/px | 10.3 px |

The survey spans 17.54 mm or about 4666 columns. With equal focal lengths the 100 µm
fiber is about 27 rows high near the optical axis, before blur. The spare height is
available for background subtraction or additional fibers. Width along dispersion
is the relevant sensor-usage metric for one fiber.

At 553 nm the two-pixel sampling interval is 0.131 nm. The illuminated ruling covers
about 20,250 grooves, giving a first-order diffraction scale of 0.027 nm. The wider
0.55 nm slit image sets the main modeled scale. Actual line FWHM also includes the
fiber intensity profile, focus, aberrations and alignment. A lamp exposure is needed
to determine the achieved value.

## Reproduce the design

From the repository root, activate the project environment and run the calculations.

~~~bash
cd instruments/takumar-50
python optics.py --drawing drawings/takumar-50-trace.svg
python hardware.py --drawing drawings/takumar-50-hardware.svg
python hardware.py --elevation drawings/takumar-50-elevation.svg
~~~

Omit the drawing flags to print just the numerical results. From this folder,
`python build_pdf.py OUTPUT.pdf` rebuilds the seven-page report with ReportLab,
lxml, Pandoc and Inkscape. Supply a dated path under `../../releases/takumar-50/`
when filing an edition.

The inputs live in `takumar-50.toml` beside this study. The
camera record supplies the detector dimensions. For a different geometry the package
accepts a copied model with the changed parameters.

~~~python
from dataclasses import replace
from echelle_optics import load_instrument

survey = load_instrument("takumar-50").spectrometer()
print(survey.detector_band_nm())
print(survey.pupil_fraction(700, fiber_na=0.22))
print(replace(survey, camera_distance_mm=90).pupil_fraction(700, fiber_na=0.22))
~~~

For groove spacing \(d\), the code solves \(m\lambda=d(\sin\alpha+\sin\beta)\)
at \(m=1\) and fixed arm separation. It maps the dispersed bundle to a flat focal
plane by \(x=f_\mathrm{cam}\tan(\beta-\beta_0)\). It launches 8192 rays from the
slit midline with equal weight in projected solid angle, intersects them with the
front openings, clear grating rectangle and camera pupil, and tests the focal-plane
coordinate against the active detector. Separate slit-edge rays give the full
projected width including anamorphic magnification. The geometric light estimate
multiplies the axial angular acceptance by the admitted area of the circular core.
This assumes the angular distribution is uniform across the small fiber face.

## First bench measurements

1. Identify the lenses and detector ROI. Measure the projected fiber spot, launch cone,
   clear ruling, mounted pupil positions and optical backfocus. An adjustable
   slit/fiber carriage and camera extension let both rear focal planes be set independently.
2. Align with a line source. Center a known green line at its predicted column,
   check a second line near each end, and fit the wavelength scale from several isolated
   lines. Mercury provides 435.8328 and 546.0735 nm references. [NIST mercury wavelengths](https://physics.nist.gov/PhysRefData/Handbook/Tables/mercurytable3.htm)
3. Record isolated lamp-line FWHM in pixels at the blue, middle and red with both slit
   widths. Convert each with its local dispersion. Use the sodium doublet as a second
   check on separation after measuring the single-line profile.
4. With a stable continuum feed and the same exposure, compare flat-field counts as
   the iris or grating setting changes. Use a calibrated source for relative spectral
   response. Second-order 200–350 nm can overlay first-order 400–700 nm for UV-rich
   sources. Compare with a characterized UV-blocking order-sorting filter that
   transmits the target band. Record the filter and window in the measured setup.
