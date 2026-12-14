Running a VISTA pipeline
========================

This walk-through goes from CASU stacked pawprints to coadds and catalogues.
It uses the DP2 setup (``LSSTCam`` profile, ``DRP-DP2.yaml``); the other
pipelines follow the same pattern with their own profile, sky map and steps
(see :doc:`pipelines`). Commands are run in a shell where the Pipelines and
``obs_vista`` are set up (:doc:`installation`).

.. code-block:: bash

   export OBS_VISTA_PROFILE=LSSTCam
   export REPO=/path/to/repo
   export PIPE=$OBS_VISTA_DIR/pipelines/DRP-DP2.yaml

1. Create the repository
------------------------

.. code-block:: bash

   butler create $REPO
   butler register-instrument $REPO lsstuk.obs.vista.VIRCAM
   butler write-curated-calibrations $REPO VIRCAM
   butler register-skymap $REPO -C $OBS_VISTA_DIR/config/$OBS_VISTA_PROFILE/makeSkyMap.py

* ``register-instrument`` adds the VIRCAM detectors and filters.
* ``write-curated-calibrations`` writes the camera geometry into the
  ``VIRCAM/calib`` collection. VISTA has no other curated calibrations, but
  later steps expect this collection.
* ``register-skymap`` registers the sky map of the profile, here
  ``lsst_cells_v2``, the same tessellation as Rubin DP2.

.. _ingest-refcats:

2. Add the reference catalogue
------------------------------

The pipelines need ``the_monster_20250219_vista`` (``ps1_pv3_3pi_20170110_vista``
for the older HSC setup). A reference catalogue is a set of FITS files, one per
HTM7 sky pixel, plus a table mapping each file to its ``htm7`` index. To make
one from your own catalogue, see `Creating a reference catalog
<https://pipelines.lsst.io/modules/lsst.meas.algorithms/creating-a-reference-catalog.html>`_
(``convertReferenceCatalog``).

Register the dataset type, ingest the files and add them to the ``refcats``
collection:

.. code-block:: bash

   REFCAT=the_monster_20250219_vista
   butler register-dataset-type $REPO $REFCAT SimpleCatalog htm7
   butler ingest-files -t direct $REPO $REFCAT refcats/$REFCAT /path/to/$REFCAT/filename_to_htm.ecsv
   butler collection-chain $REPO --mode extend refcats refcats/$REFCAT

``filename_to_htm.ecsv`` has two columns, ``filename`` and ``htm7``. ``-t
direct`` leaves the files where they are; use ``-t copy`` to copy them into
the repository.

3. Ingest the VISTA exposures
-----------------------------

.. code-block:: bash

   butler ingest-raws $REPO /data/vista/*/*_st.fit -t direct --output-run VIRCAM/raw/all
   butler define-visits $REPO VIRCAM

``ingest-raws`` reads each file's headers with the VIRCAM translator and
records one ``raw`` dataset per detector. ``define-visits`` groups exposures
into visits. For VISTA each exposure is its own visit.

Check what was ingested:

.. code-block:: bash

   butler query-dimension-records $REPO exposure --where "instrument='VIRCAM'"
   butler query-data-ids $REPO exposure detector --datasets raw --collections VIRCAM/raw/all

.. _ingest-confidence:

4. Ingest the confidence maps
-----------------------------

The confidence maps (CASU ``*_st_conf.fit`` files) are ingested with
``ingest-files``. Their table needs the file name and the data ID of the
matching raw:

.. code-block:: bash

   butler register-dataset-type $REPO confidence ExposureF \
       instrument band physical_filter exposure detector
   butler ingest-files -t direct --formatter lsstuk.obs.vista.VircamRawFormatter \
       --data-id instrument=VIRCAM \
       $REPO confidence VIRCAM/confidence confidence.ecsv

where ``confidence.ecsv`` lists ``filename``, ``exposure`` and ``detector``,
one row per detector of each file. The exposure ids are those recorded by
``ingest-raws``; list them with ``butler query-dimension-records $REPO
exposure``. ``VircamRawFormatter`` reads the extension of the requested
detector from the multi-extension confidence file.

If you have no confidence maps, turn them off with ``-c
vircamIsr:doVircamConfidence=False`` in the ``pipetask`` commands below.

5. Collect the inputs
---------------------

A chained collection saves listing every input each time:

.. code-block:: bash

   butler collection-chain $REPO VIRCAM/defaults \
       VIRCAM/raw/all VIRCAM/confidence VIRCAM/calib refcats skymaps

6. Run the pipeline
-------------------

Run the steps in order, each reading the previous step's output. ``-j``
sets the number of parallel processes. Start with a small data query to check
the setup.

Single-frame processing (ISR, calibration, variance scaling and source
tables), per exposure and detector:

.. code-block:: bash

   pipetask run -b $REPO -i VIRCAM/defaults -o u/$USER/step1 \
       -p $PIPE#step1 -j 8 --register-dataset-types \
       -d "instrument='VIRCAM' AND band IN ('J','K')"

Visit- and tract-level products (visit summaries, isolated stars, final
PSF characterisation). Constrain this step by sky map, not tract or patch, so
that visits are complete:

.. code-block:: bash

   pipetask run -b $REPO -i u/$USER/step1 -o u/$USER/step2 \
       -p $PIPE#step2 -j 8 --register-dataset-types \
       -d "instrument='VIRCAM' AND skymap='lsst_cells_v2'"

Coadds and catalogues, for a tract (and optionally patches). ``step3a`` makes
the warps, ``step3b`` the coadds and detections, and ``step3c`` the merged
detections, deblending and measurement:

.. code-block:: bash

   for STEP in step3a step3b step3c; do
       pipetask run -b $REPO -i u/$USER/step2 -o u/$USER/$STEP \
           -p $PIPE#$STEP -j 8 --register-dataset-types \
           -d "skymap='lsst_cells_v2' AND tract=5063"   # a tract you have data in
   done

For joint optical and VISTA catalogues, ``step3c`` also needs the optical
coadds and detections in the repository, on the same sky map, before it runs.
For DP2 they are made from the public Rubin cell coadds with
``pipelines/DP2-optical-detection.yaml`` (see :doc:`pipelines`).

Useful options:

* ``pipetask qgraph`` with the same arguments builds the quantum graph without
  running it. ``--show graph`` prints it, to check what would run.
* ``--extend-run --skip-existing-in OUTPUT`` resumes an interrupted run.
* ``-c LABEL:FIELD=VALUE`` overrides a configuration value for one run.

7. Look at the results
----------------------

.. code-block:: bash

   butler query-collections $REPO "u/$USER/*"
   butler query-datasets $REPO deep_coadd object_ref_measurement --collections u/$USER/step3c

.. code-block:: python

   from lsst.daf.butler import Butler

   butler = Butler("/path/to/repo", collections="u/rshirley/step3c")
   coadd = butler.get("deep_coadd", skymap="lsst_cells_v2", tract=5063, patch=24, band="J")
   cat = butler.get("object_ref_measurement", skymap="lsst_cells_v2", tract=5063, patch=24)

Processing large areas
----------------------

``pipetask run`` uses a single machine. For survey-scale processing use the
`Batch Processing Service (BPS)
<https://pipelines.lsst.io/modules/lsst.ctrl.bps/quickstart.html>`_. A BPS
submit file names the pipeline, inputs, output and data query, and BPS runs
the quantum graph on a cluster (HTCondor, Slurm via Parsl, and others):

.. code-block:: yaml

   pipelineYaml: "${OBS_VISTA_DIR}/pipelines/DRP-DP2.yaml#step1"
   project: vista
   campaign: dp2
   payload:
     payloadName: vista_step1
     butlerConfig: /path/to/repo
     inCollection: VIRCAM/defaults
     dataQuery: "instrument='VIRCAM'"

.. code-block:: bash

   bps submit vista_step1.yaml

Remember to export ``OBS_VISTA_PROFILE`` in the environment of the batch jobs
as well.
