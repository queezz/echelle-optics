# Instruments and Cameras

Home and lab spectrometers and their cameras are described in settings files that
ship with the package. Code that needs an instrument, such as `echelle_spectra` choosing
how to treat a frame or drawing a layout, reads them from here, not from constants of its
own.

| Folder | Holds |
|---|---|
| `instruments/<id>/<id>.toml` | one design, its family-specific optics, cameras, drawings, sources and open questions |
| `src/echelle_optics/data/cameras/<id>.toml` | one shared camera record with sensor size, pixel pitch, file format and reader |
| `instruments/<id>/drawings/` | drawings belonging to that instrument |
| `releases/<id>/` | dated reports for that instrument |

Every number in a settings file names its source under `[[source]]`. Where the sources
disagree, the file keeps the disagreement under `[[open]]` instead of choosing one.
The files are hand-edited TOML; the comments in them are part of the record.

---

## The instruments

The [Takumar 50 mm home design](../../instruments/takumar-50/README.md), id `takumar-50`, is a fiber-fed
single-order reflection spectrometer. Its record preserves the 600 grooves/mm Hermes
layout and gives the proposed 900 grooves/mm survey configuration.

### Cross-dispersed echelles

| Id | Instrument | Echelle | Imaging f | Cameras (now first) | Orders |
|---|---|---|---|---|---|
| `nifs-black` | NIFS black echelle: Tanaka 2012 body, Shinohara 2012 fore-optics | 46.1 gr/mm, 32° | 304.8 mm mirror | `andor-zyla-5.5`, `andor-dv435` | 30–58 |
| `three-lens` | Shinohara 2014 three-lens camera-lens echelle | 52.67 gr/mm, 63.5° | 180 mm lens | `orca-flash4` | 48–81 |
| `two-lens` | Kamebuchi 2015 two-lens echelle (Fukuda 2020, Raman) | 52.67 gr/mm, 63.5° | 180 mm lens | `orca-flash4` | not stated |
| `raman` | Raman echelle, Kurosawa 2021; Hayashi 2024/2026 | 52.67 gr/mm, 63.5° | 105 mm lens | `orca-flash4-v2`, `orca-flash4` | 40–83 |
| `fujii-compact` | Fujii's compact echelle (gone; reconstructed) | 31.6 gr/mm, 63.9° | 100 mm lens | `orca-quest` | 86–95 used |

`three-lens`, `two-lens` and `raman` may be one set of parts rebuilt twice: Kamebuchi
writes that his lenses, echelle and camera are the ones Shinohara used.

## The cameras

| Id | Camera | Sensor | Frames read by |
|---|---|---|---|
| `andor-dv435` | Andor DV435-BV CCD | 1024 × 1024, 13 µm | `sif_parser` |
| `andor-zyla-5.5` | Andor Zyla 5.5 sCMOS | 2560 × 2160, 6.5 µm | `sif_parser` |
| `orca-flash4-v2` | Hamamatsu ORCA-Flash4.0 V2, C11440-22CU | 2048 × 2048, 6.5 µm | `orca-flash` (planned) |
| `orca-flash4` | Hamamatsu ORCA-Flash4.0, C11440-22C (Camera Link only) | 2048 × 2048, 6.5 µm | `orca-flash` (planned) |
| `orca-quest` | Hamamatsu ORCA-Quest, C15550-20UP | 4096 × 2304, 4.6 µm | TIFF |
| `touptek-atr2600m` | ToupTek ATR2600M, IMX571 mono reference for the proposed RisingCam layout | 6224 × 4168, 3.76 µm | FITS when saved as FITS |

The tables above are a summary; the settings files are the record.

---

## Using them

```python
from echelle_optics import list_instruments, load_instrument, load_camera

list_instruments()
# ['fujii-compact', 'nifs-black', 'raman', 'takumar-50', 'three-lens', 'two-lens']

raman = load_instrument("raman")
spec = raman.spectrometer()                 # with the camera mounted now
table = spec.order_table(*raman.orders)     # orders 40-83

spec_q = raman.spectrometer("orca-quest")   # any known camera, to model a rebuild

for q in raman.open_questions:
    print(q["topic"], ":", q["text"])

raman.settings["cross_disperser"]           # the whole file, as a dict
load_camera("orca-flash4-v2").settings["dark_offset_counts"]   # 100
```

Names are matched ignoring case, by id or by an alias in the file: `"black"` finds
`nifs-black`, `"fujii"` finds `fujii-compact`. `load_instrument("nifs-black").spectrometer()`
equals `lhd_cmos_echelle()`.

`Instrument.focal_length_mm` is the imaging (camera-side) focal length, which sets the
dispersion on the sensor; the collimator is in `settings["collimator"]`.

---

## Drawings

`Instrument.drawing_paths()` and `drawing_path(name)` return the files.

### NIFS black echelle, in plan

Drawn to scale from Shinohara's CAD file of the instrument, with the correcting optics
also seen from the side. The prism is drawn as the CAD file has it (a 45° block); the
theses and the order spacing say 60° (see the file's `[[open]]`).

![NIFS black echelle in plan](../../instruments/nifs-black/drawings/nifs-echelle-plan.svg)

### Raman echelle

(a) the Raman set-up, (b) the spectrometer with its crossed slits and the echelle on its
stray-light box, (c) the orders on the camera.

![Raman echelle](../../instruments/raman/drawings/raman-spectrometer.svg)

### Fujii's compact echelle, reconstructed in plan

Reconstructed from photographs of the instrument; it no longer exists.

![Fujii's compact echelle in plan](../../instruments/fujii-compact/drawings/fujii-echelle-plan.svg)

---

## Adding an instrument or a camera

Version-1 instrument files without a `family` use the echelle model. A file with
`family = "single-order"` uses the fixed-arm first-order reflection model. To record
another architecture, set its family (for example `family = "prism"`) and
`model = "catalog-only"`. Give it an id, name, cameras, drawings and sources.
Empty lists are valid for cameras and drawings. The loader exposes its settings for
inspection and reports the model's availability when asked to calculate a spectrum.

1. Copy the closest settings file to `instruments/<id>/<id>.toml` or
   `src/echelle_optics/data/cameras/<id>.toml`. Match the filename to the id.
2. Fill what a source states and name the source under `[[source]]`. Leave out what no
   source states; put disagreements under `[[open]]`.
3. Put each drawing in the instrument's `drawings/` folder and list its unique filename
   under `drawings`. Link the new design from the [instrument index](../../instruments/README.md).
4. Run the tests: every camera an instrument names must exist, every drawing must belong
   to an instrument, and drawings must not carry machine paths.

Calibration data (order traces, wavelength tables) stays separate and dated, as in
[Empirical Wavelengths](empirical_wavelengths.md).
