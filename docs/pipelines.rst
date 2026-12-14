The pipelines
=============

The pipelines are in ``pipelines/``. Each imports Rubin's
``DRP-minimal-calibration`` pipeline from ``drp_pipe`` and replaces or adds
the VISTA-specific tasks: ``vircamIsr`` instead of ``isr``, and
``vircamMeasure`` for coadd measurement with the VISTA reference catalogue.

Which pipeline?
---------------

==================  =============  =================  ===============  ==============
Pipeline            Profile        Sky map            Stack release    Purpose
==================  =============  =================  ===============  ==============
``DRP.yaml``        ``HSC``        ``hscPdr2``        v29              VISTA with HSC
``DRP-DP1.yaml``    ``ComCam``     ``lsst_cells_v1``  v29              VISTA with DP1
``DRP-DP2.yaml``    ``LSSTCam``    ``lsst_cells_v2``  recent weekly    VISTA with DP2
==================  =============  =================  ===============  ==============

The stack release matters because ``drp_pipe`` changes between releases:

* v30 renamed ``finalizeCharacterization`` to
  ``finalizeCharacterizationDetector``. ``DRP.yaml`` and ``DRP-DP1.yaml`` use
  the old name and so need v29; ``DRP-DP2.yaml`` uses the new one.
* ``DRP-DP2.yaml`` uses ``lsst.pipe.tasks.rewrite_images``, which is newer
  than v30.0.3, so it needs a recent weekly.

The tests check each pipeline against the release it targets (see
:doc:`development`).

Steps
-----

All three pipelines have the same first steps:

``step1``
   Per exposure and detector: ``vircamIsr``, ``calibrateImage`` and
   ``transformSourceTable``. DP2 adds ``scaleVarianceCalexp``.

``step2``
   Per visit and tract: source and visit-summary consolidation,
   ``isolatedStarAssociation``, final PSF characterisation and the visit
   tables. Run with a sky map constraint, not tract or patch.

``singleFrame``
   ``step1`` plus the visit-level tables, without the tract-level tasks.

The coadd steps differ:

=========  =====================================  ======================================  ==========================================
Subset     ``DRP.yaml``                           ``DRP-DP1.yaml``                        ``DRP-DP2.yaml``
=========  =====================================  ======================================  ==========================================
step3a     warps, coadds, detection               warps                                   warps (direct and PSF-matched)
step3b     merging, deblending, measurement,      visit selection, coadds, detection      coadds (exposure and cell coadds),
           forced photometry, object tables                                               detection, cell-coadd rewrite
step3c     good-seeing templates                  merging, deblending, measurement,       merging, deconvolution, Scarlet
                                                  forced photometry                       deblending, measurement, forced phot.
=========  =====================================  ======================================  ==========================================

``step3`` runs all of the coadd tasks at once.

``processCcd`` and the other subsets defined in ``drp_pipe`` itself are not
supported: they use the standard ``isr`` task, to which the VIRCAM
``isr.py`` configuration does not apply.

DP2 outputs
-----------

``DRP-DP2.yaml`` follows the Rubin DP2 data model and dataset names:

* ``direct_warp`` and ``psf_matched_warp``;
* ``deep_coadd_predetection``, ``deep_coadd_cell_predetection``,
  ``deep_coadd`` and ``deep_coadd_cell``;
* ``object_detection``, ``object_detection_merged``, ``object_deblend``,
  ``object_unforced_measurement``, ``object_ref_measurement`` and the forced
  photometry.

Optical inputs for DP2
----------------------

``DP2-optical-detection.yaml`` is a helper pipeline for the LSSTCam instrument
(``lsst.obs.lsst.LsstCam``), not VIRCAM. It recreates the DP2 optical
detection products (``object_detection`` and the coadds it is measured on)
from the public Rubin cell coadds, so that they can be merged with the VISTA
detections in ``step3c``. Run it on the optical data in the same repository
and sky map before the VISTA ``step3c``.
