# The Camera files

The files here describe the VISTA VIRCAM Camera. We need to specify the pixel dimensions, gain, saturation and readout noise.

The camera is defined in a single yaml file, [vircam.yaml](vircam.yaml), built by the notebook [1_Build_detectors.ipynb](1_Build_detectors.ipynb).

The camera geometry must be specified in order to generate the first WCS solution before fitting which must at least generate a list of calibrators that overlap with the exposures.

Saturation values are taken from :

http://casu.ast.cam.ac.uk/surveys-projects/vista/technical/linearity-sequences

and gain values are taken from 

http://casu.ast.cam.ac.uk/surveys-projects/vista/technical/vista-gain

The gains in `vircam.yaml` are the CASU values in e-/ADU (median 4.2), the average over the bands in `gain.csv`. The read noise in `vircam.yaml` is the CASU read noise in `readout_noise.csv`, averaged over the Z, Y and J bands and divided by the gain, so it is in ADU.

The LSST Science Pipelines expect amplifier read noise in electrons, so the standard ISR variance would underestimate the read noise. `VircamIsrTask` rebuilds the variance from the CASU confidence map and uses the read noise in ADU, consistent with `vircam.yaml`.
