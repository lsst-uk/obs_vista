Science Pipelines concepts for VISTA users
==========================================

This page summarises the parts of the LSST Science Pipelines you need to run
``obs_vista``. The full documentation is at https://pipelines.lsst.io; the
`Data Butler <https://pipelines.lsst.io/modules/lsst.daf.butler/index.html>`_
and `pipe_base <https://pipelines.lsst.io/modules/lsst.pipe.base/index.html>`_
pages are the most relevant.

The Butler and data repositories
--------------------------------

All inputs and outputs live in a **data repository** managed by the **Butler**.
A repository is a directory (or a database plus file store) created with
``butler create``. You never address files by path: you ask the Butler for a
**dataset** by its **dataset type** and **data ID**, for example the
``raw`` image of VIRCAM exposure 658653, detector 10.

Dataset types
   The kind of product, with its storage class and dimensions. ``raw``,
   ``deep_coadd`` and ``object_detection`` are examples.
   ``obs_vista`` adds ``confidence``, the CASU confidence map of each raw
   exposure and detector.

Dimensions and data IDs
   The keys that identify a dataset. For VISTA the important ones are:

   * ``instrument``: always ``VIRCAM``;
   * ``exposure`` and ``visit``: one VISTA exposure (see :doc:`vista`);
   * ``detector``: 1–16, one per VIRCAM array;
   * ``band`` and ``physical_filter``: e.g. ``J`` and ``VIRCAM-J``;
   * ``skymap``, ``tract`` and ``patch``: the sky tessellation used for
     coadds.

Collections
   Datasets are grouped into **collections**. A **RUN** collection holds
   datasets written together, such as the raw ingest or one pipeline run.
   A **CHAINED** collection is an ordered list of other collections that is
   searched in turn, so a single name can stand for "raws + calibrations +
   reference catalogues". ``pipetask run -o NAME`` creates a chained
   collection of that name, holding a new timestamped RUN plus the inputs.

You can inspect a repository from the command line:

.. code-block:: bash

   butler query-collections REPO
   butler query-datasets REPO deep_coadd --collections OUTPUT --where "band='J'"
   butler query-data-ids REPO exposure detector --datasets raw --collections VIRCAM/raw/all

or from Python:

.. code-block:: python

   from lsst.daf.butler import Butler

   butler = Butler("REPO", collections="VIRCAM/raw/all")
   raw = butler.get("raw", instrument="VIRCAM", exposure=658653, detector=10)

Tasks, pipelines and subsets
----------------------------

A **PipelineTask** performs one step, such as instrument signature removal or
coadd assembly, on one unit of data. A **pipeline** is a YAML file listing
tasks by **label**, their configuration and named **subsets** of labels. The
``obs_vista`` pipelines are in ``pipelines/``. They import Rubin's
``drp_pipe`` pipelines and replace or add the VISTA-specific tasks. See
`Creating a pipeline
<https://pipelines.lsst.io/modules/lsst.pipe.base/creating-a-pipeline.html>`_.

Large pipelines are run in steps by naming a subset after ``#``:

.. code-block:: bash

   pipetask run -p $OBS_VISTA_DIR/pipelines/DRP-DP2.yaml#step1 ...

Each step must finish before the next starts, because later steps need
complete visits or tracts.

Quantum graphs
   Before running, ``pipetask`` works out every unit of work (a **quantum**,
   e.g. one task on one exposure and detector) and its inputs and outputs.
   This **quantum graph** is built from the pipeline, the input collections
   and the **data query** (``-d``), a SQL-like expression over dimensions such
   as ``"instrument='VIRCAM' AND band IN ('J','K')"``.

Configuration
-------------

Every task has a configuration (``pex_config``). Values are set, in order of
increasing priority, by:

1. the task's defaults;
2. the instrument's configuration files: for VIRCAM, the file named after the
   task label in ``config/<profile>/``, e.g. ``config/LSSTCam/calibrateImage.py``
   for the ``calibrateImage`` label;
3. ``config`` blocks in the pipeline YAML;
4. command-line overrides: ``-c LABEL:FIELD=VALUE`` or
   ``-C LABEL:FILE``.

Use ``pipetask build -p PIPELINE --show config=LABEL::FIELD`` to see the final
value of a field. The configuration used is saved with the outputs of every
run.

Running at scale
----------------

``pipetask run -j N`` runs quanta in parallel on one machine. For large areas
use the `Batch Processing Service (BPS)
<https://pipelines.lsst.io/modules/lsst.ctrl.bps/quickstart.html>`_, which
submits the quantum graph to a workflow system such as HTCondor, Parsl or
Slurm.
