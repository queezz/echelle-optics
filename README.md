# Spectrometer designs and optics

This repository collects spectrometer designs, their sources, and the calculations behind
them. The Python package is `echelle_optics`.

Browse the [instrument folders](instruments/README.md) and [dated design releases](releases/README.md).

- **Home instruments.** The [Takumar 50 mm design study](instruments/takumar-50/README.md) compares
  single-order reflection gratings, traces a fiber cone through two camera lenses, and
  sizes a visible survey for a monochrome APS-C sensor.
- **Lab echelles.** The [instrument catalog](docs/guide/instruments.md) includes the LHD
  CMOS, lens echelles and Raman instrument. The toolkit calculates order tables, reads
  measured detector geometry and renders synthetic frames.
- **Other optical layouts.** Any family can have a sourced catalog record and drawings
  before it has a numerical model. See the catalog's instructions for adding a design.

The lab's echelles and cameras (the NIFS black echelle, the lens echelles up to the Raman
echelle, Fujii's compact echelle; Andor and Hamamatsu cameras) are settings files with their
sources and drawings: `load_instrument("raman")`, see *Instruments and Cameras* in the docs.

**[Documentation](https://queezz.github.io/echelle-optics)**

---

## Virtual environment


```bash
python -m venv ~/.venvs/echelle-optics
source ~/.venvs/echelle-optics/bin/activate
```


```powershell
python -m venv $HOME\.venvs\echelle-optics
$HOME\.venvs\echelle-optics\Scripts\Activate.ps1
```

---

## Install

```bash
pip install -e ".[dev]"
pytest
```
