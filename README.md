# obs_vista

[![tests](https://github.com/lsst-uk/obs_vista/actions/workflows/tests.yml/badge.svg)](https://github.com/lsst-uk/obs_vista/actions/workflows/tests.yml)
[![docs](https://readthedocs.org/projects/obs-vista/badge/?version=latest)](https://obs-vista.readthedocs.io/en/latest/)

`obs_vista` lets the [LSST Science Pipelines](https://pipelines.lsst.io) process imaging from VIRCAM, the near-infrared camera on ESO's VISTA telescope. It defines the camera, reads the CASU-processed VISTA images and provides the configuration and pipelines to go from exposures to calibrated images, coadds and catalogues.

Its main use is joint processing of the VISTA Z, Y, J, H and K bands with optical data from Rubin (DP1, DP2) and Hyper Suprime-Cam, on the same sky map, so objects are detected and measured consistently across all bands.

**Documentation:** https://obs-vista.readthedocs.io (source in [`docs/`](docs)). It covers installation, the Science Pipelines concepts you need, VISTA specifics and a step-by-step guide to running a pipeline.

## Quick start

Install the Science Pipelines with [lsstinstall](https://pipelines.lsst.io/install/lsstinstall.html), then set up `obs_vista` from a checkout:

```bash
source /path/to/lsst_stack/loadLSST.sh
setup lsst_distrib

git clone https://github.com/lsst-uk/obs_vista.git
setup -j -r obs_vista

export OBS_VISTA_PROFILE=LSSTCam   # configuration profile: HSC, ComCam or LSSTCam
```

Create a repository, ingest VISTA exposures and run the first step:

```bash
butler create repo
butler register-instrument repo lsstuk.obs.vista.VIRCAM
butler write-curated-calibrations repo VIRCAM
butler register-skymap repo -C $OBS_VISTA_DIR/config/$OBS_VISTA_PROFILE/makeSkyMap.py
butler ingest-raws repo /data/vista/*_st.fit -t direct --output-run VIRCAM/raw/all
butler define-visits repo VIRCAM

pipetask run -b repo -i VIRCAM/raw/all,VIRCAM/calib,refcats,skymaps -o u/$USER/step1 \
    -p $OBS_VISTA_DIR/pipelines/DRP-DP2.yaml#step1 -j 8 --register-dataset-types \
    -d "instrument='VIRCAM' AND band='J'"
```

This also needs a reference catalogue and, by default, the CASU confidence maps (`butler ingest-confidence repo /data/vista`). The [running guide](docs/running.rst) covers these and the later steps.

## Pipelines

| Pipeline | Profile | Sky map | Stack release | Use |
|---|---|---|---|---|
| `pipelines/DRP.yaml` | `HSC` | `hscPdr2` | v29 | VISTA with HSC |
| `pipelines/DRP-DP1.yaml` | `ComCam` | `lsst_cells_v1` | v29 | VISTA with Rubin DP1 |
| `pipelines/DRP-DP2.yaml` | `LSSTCam` | `lsst_cells_v2` | v30.0.12 or later | VISTA with Rubin DP2 |

Run them in steps (`#step1`, `#step2`, `#step3a`–`#step3c`). See [docs/pipelines.rst](docs/pipelines.rst).

## Repository layout

- [`camera/`](camera): the VIRCAM camera definition (`vircam.yaml`), the notebook that builds it, and the CASU gain, read noise and saturation tables.
- [`config/`](config): task configuration for each profile (`HSC`, `ComCam`, `LSSTCam`), one file per task label.
- [`pipelines/`](pipelines): pipeline definitions for `pipetask`.
- [`python/lsstuk/obs/vista/`](python/lsstuk/obs/vista): the instrument, raw formatter, header translator, filters and VISTA-specific tasks.
- [`tests/`](tests): tests, run inside the Science Pipelines.
- [`docs/`](docs): the documentation.
- [`ups/`](ups): the EUPS table listing dependencies.

## Tests

With the Pipelines and `obs_vista` set up, run `pytest tests`. GitHub Actions runs them for each pull request inside Rubin's `ghcr.io/lsst/scipipe` Docker images. Each pipeline is tested against the stack release it targets.

## Background

The package began as a modification of the [obs_necam](https://github.com/jrmullaney/obs_necam) template and draws on [obs_subaru](https://github.com/lsst/obs_subaru), [obs_decam](https://github.com/lsst/obs_decam) and [obs_lsst](https://github.com/lsst/obs_lsst). VIRCAM's calibration is described in [González-Fernández et al. 2018](https://ui.adsabs.harvard.edu/abs/2018MNRAS.474.5459G/abstract); see also the [CASU VISTA technical pages](http://casu.ast.cam.ac.uk/surveys-projects/vista/technical).

## License

Copyright 2019 University of Southampton. Licensed under the Apache License, Version 2.0; see [LICENSE](LICENSE).
