# Changelog

## Unreleased

- Broaden the instrument catalog to home and lab spectrometers, including records for
  optical families awaiting a model. Add the Hermes Takumar layout, the IMX571 camera
  reference and a reproducible visible-survey grating and slit comparison. Include
  front-rim clipping, a dimensioned bench plan from home CAD, and a printable design study.
- File instrument records, drawings and design sources together in `instruments/<id>/`.
  Collect dated design reports in `releases/<id>/`.

## 0.2.0 (2026-11-26)

- The lab's echelle spectrometers and cameras as settings files, each number with its
  source and the points the sources leave open: instruments `nifs-black`, `three-lens`,
  `two-lens`, `raman`, `fujii-compact` (`data/instruments/`); cameras `andor-dv435`,
  `andor-zyla-5.5`, `orca-flash4-v2`, `orca-flash4`, `orca-quest` (`data/cameras/`).
- Drawings of the NIFS black echelle, the Raman echelle and Fujii's compact echelle
  (`data/drawings/`), served by the docs site through a hook (`tools/mkdocs_drawings.py`).
- `instruments.py`: `list_instruments`, `load_instrument`, `list_cameras`, `load_camera`,
  `drawing_path`; `Instrument.spectrometer(camera)` builds the optical model from a file.
- The NIFS echelle's sCMOS is an Andor Zyla 5.5 (Ishihara et al. 2021; the SIF files'
  DetectorType ZYLA-5.5-CL10-S-S), not a Zyla 4.2 as the docs and docstring said.
- New guide page: Instruments and Cameras. New dependency on Python 3.10 only: `tomli`.

## 0.1.0

- Echelle physics, detector geometry, empirical wavelength solution and synthetic images
  for the LHD CMOS (NIFS) echelle.
