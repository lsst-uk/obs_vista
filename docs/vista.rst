VISTA and VIRCAM specifics
==========================

This page describes how ``obs_vista`` maps VISTA data onto the Science
Pipelines' model. We use the telescope name VISTA for the telescope and VIRCAM
for the camera; the Butler instrument is ``VIRCAM``
(``lsstuk.obs.vista.VIRCAM``).

The calibration of VIRCAM is described in `González-Fernández et al. 2018
<https://ui.adsabs.harvard.edu/abs/2018MNRAS.474.5459G/abstract>`_. Technical
details are on the `CASU VISTA pages
<http://casu.ast.cam.ac.uk/surveys-projects/vista/technical>`_.

Input data
----------

``obs_vista`` processes images already reduced by the VISTA Data Flow System
at CASU, not the ESO raw frames. The usual inputs are the CASU stacked
pawprint files (``*_st.fit``). Each holds the 16 VIRCAM detectors in
extensions 1–16, with the stacked image, a WCS fitted by CASU and the
observation metadata in the headers. For the Butler these files are the
``raw`` dataset type: one ``exposure`` per file and one dataset per detector.

Because CASU has already removed the instrumental signature, the ISR step
(``vircamIsr``) mostly turns off bias, dark and flat correction. It builds the
mask and variance planes and, if enabled, applies the confidence map (below).

The initial WCS of each detector is built from the boresight (the CASU WCS
reference point), the position angle and the camera geometry (see
``VircamRawFormatter.makeWcs``). The CASU header WCS is read but not used.
``calibrateImage`` then fits the WCS against the reference catalogue.

Header translation
------------------

``butler ingest-raws`` reads the headers with the ``VircamTranslator``
(``python/lsstuk/obs/vista/translators/vircam.py``), which recognises files
with ``INSTRUME`` = ``VIRCAM``. The main mappings are:

=========================  =============================================
Observation property       VIRCAM header
=========================  =============================================
``observation_id``         ``ESO DET EXP NO``
``detector_num``           ``ESO DET CHIP NO``
``exposure_time``          ``EXPTIME``
``datetime_begin``         ``DATE-OBS``
``boresight_rotation``     ``ESO TEL POSANG``
``altaz_begin``            ``ESO TEL ALT``, ``ESO TEL AZ`` + 180°
``boresight_airmass``      mean of ``ESO TEL AIRM START``/``END``
``location``               ``ESO TEL GEOLAT``/``GEOLON``/``GEOELEV``
``temperature``            ``ESO INS THERMAL AMB MEAN``
``physical_filter``        ``VIRCAM-`` + ``ESO INS FILT1 NAME``
=========================  =============================================

ESO measures azimuth from south through west, so 180° is added to give the
usual north-through-east azimuth. The filter falls back to ``FILTER``, then to
the name of the CASU flat (``FLATCOR``). Detectors are named ``ccd1`` to
``ccd16``, as in the camera definition.

The camera
----------

The camera is defined in ``camera/vircam.yaml``, built by the notebook
``camera/1_Build_detectors.ipynb``. It has 16 detectors, ``ccd1`` to
``ccd16`` (ids 1–16), each read as a single amplifier. Gains, read noise and
saturation levels come from CASU and are tabulated in ``camera/gain.csv``,
``camera/readout_noise.csv`` and ``camera/saturation.csv``. The gains are
the CASU values in e⁻/ADU. The read noise in ``vircam.yaml`` is the CASU read
noise divided by the gain, i.e. in ADU, although the Pipelines expect
electrons; ``vircamIsr`` uses it in ADU when it rebuilds the variance from the
confidence map.

Filters
-------

===================  ======  ===========================================
``physical_filter``  band    Notes
===================  ======  ===========================================
``VIRCAM-Z``         Z       VISTA Z
``VIRCAM-Y``         Y       VISTA Y
``VIRCAM-J``         J       VISTA J
``VIRCAM-H``         H       VISTA H
``VIRCAM-Ks``        K       VISTA Ks; the band is called ``K``
``EXT-U`` …          u … y   External optical bands, see below
``NONE``             Clear   Unrecognised or missing filter
===================  ======  ===========================================

The VISTA bands use upper-case names (``Z``, ``Y``) so that they are distinct
from the optical ``z`` and ``y``. The ``EXT-*`` filters let optical data from
HSC, ComCam and LSSTCam be ingested under the VIRCAM instrument for joint
processing. Their aliases include the HSC and Rubin filter names, e.g.
``W-S-G+``, ``ComCam-g`` and ``g_6``.

Confidence maps
---------------

CASU supplies a confidence map for each stacked image, giving the relative
weight of each pixel. ``obs_vista`` stores these as a separate dataset type,
``confidence`` (``ExposureF``, dimensions ``instrument``, ``band``,
``physical_filter``, ``exposure``, ``detector``). When
``doVircamConfidence`` is true, which all the profiles set in ``isr.py``,
``vircamIsr`` requires the confidence map as an input and uses it in the
variance plane. See :ref:`ingest-confidence` for how to ingest them.

Variance scaling
----------------

The DP2 pipeline adds ``scaleVarianceCalexp``
(``lsstuk.obs.vista.ScaleVarianceCalexpTask``). It rescales the variance
plane of each calibrated exposure to match the measured pixel noise, and
records the factor in the ``VARIANCE_SCALE`` header keyword.

.. _profiles:

Configuration profiles
----------------------

VISTA data are processed to match an optical survey: the sky map, reference
catalogue and measurement settings follow the survey they will be combined
with. The VIRCAM instrument therefore has several sets of configuration files,
chosen with the ``OBS_VISTA_PROFILE`` environment variable (case-insensitive):

=============  ========================  ====================  =========================
Profile        Directory                 Sky map               Used with
=============  ========================  ====================  =========================
``HSC``        ``config/HSC``            ``hscPdr2``           ``DRP.yaml``, HSC fusion
``ComCam``     ``config/ComCam``         ``lsst_cells_v1``     ``DRP-DP1.yaml``, DP1
``LSSTCam``    ``config/LSSTCam``        ``lsst_cells_v2``     ``DRP-DP2.yaml``, DP2
=============  ========================  ====================  =========================

The sky map of each profile is defined in its ``makeSkyMap.py``. Each file in
a profile directory overrides the configuration of the task with the same
label, e.g. ``config/LSSTCam/calibrateImage.py``.

Reference catalogues
--------------------

Astrometric and photometric calibration need a reference catalogue in the
Butler format. The current pipelines use ``the_monster_20250219_vista``, a
version of Rubin's "The Monster" catalogue with VISTA bands, and the older
HSC configuration uses ``ps1_pv3_3pi_20170110_vista``. These names are set in
the profile configs (``calibrateImage.py``, ``calibrate.py``) and in the
``refCat`` connections of the pipelines. See :ref:`ingest-refcats`.
