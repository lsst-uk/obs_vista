Development
===========

Repository layout
-----------------

``camera/``
   The camera definition (``vircam.yaml``), the notebook that builds it and
   the CASU gain, read-noise and saturation tables.

``config/<profile>/``
   Task configuration overrides for each profile (``HSC``, ``ComCam``,
   ``LSSTCam``). A file applies to the pipeline task with the same label.

``pipelines/``
   The pipeline definitions (:doc:`pipelines`).

``python/lsstuk/obs/vista/``
   The code: the ``VIRCAM`` instrument (``_instrument.py``), the raw formatter
   (``rawFormatter.py``), the header translator (``translators/vircam.py``),
   the filters (``vircamFilters.py``), ``VircamIsrTask``,
   ``ScaleVarianceCalexpTask`` and the confidence-map ingest
   (``confidence.py``, with the ``butler ingest-confidence`` command in
   ``cli/``).

``tests/``
   Tests run with ``pytest`` inside the Science Pipelines.

``ups/obs_vista.table``
   The EUPS table: dependencies and environment variables.

Tests
-----

With the Pipelines and ``obs_vista`` set up:

.. code-block:: bash

   pytest tests

``test_instrument.py`` checks the instrument and its profiles, the camera
(16 detectors, gains against ``camera/gain.csv``), the filters and
registration in a temporary Butler repository.

``test_translator.py`` checks the header translation against real CASU
headers, stored as YAML in ``tests/data`` (one VIDEO Ks pawprint, detectors 1
and 10): identifiers, filter, times, pointing, altitude, azimuth, airmass and
location. It needs only ``astro_metadata_translator``.

``test_ingest.py`` ingests a real CASU pawprint and its confidence map,
shrunk to 64×64 pixels per detector (``tests/data``, made with
``tests/data/make_fixtures.py``). It uses ``obs_base``'s ``IngestTestBase``
for the raws: every transfer mode, reading a raw back, the curated camera and
visit definition. It also tests ``ingest_confidence`` and its ``butler``
command.

``test_isr.py`` checks the variance plane that ``VircamIsrTask`` builds from a
confidence map, including pixels with zero confidence.

``test_pipelines.py`` builds every subset defined in the pipeline files, as
``pipetask`` would. That imports every task and applies every configuration
override, so tasks or configuration fields that a new stack release renames
or removes are caught. Choose the pipelines with
``OBS_VISTA_TEST_PIPELINES``, e.g.
``OBS_VISTA_TEST_PIPELINES="DRP-DP2.yaml:LSSTCam"`` (pipeline file and
profile).

Continuous integration
----------------------

``.github/workflows/lint.yml`` runs ``ruff`` (pyflakes checks, configured in
``pyproject.toml``) and ``yamllint`` (``.yamllint.yaml``) on every pull
request. Run them locally with ``ruff check python tests config`` and
``yamllint --strict .``.

``.github/workflows/tests.yml`` runs the tests on GitHub Actions for every
pull request to ``master`` and every push to ``master``, inside Rubin's
``ghcr.io/lsst/scipipe`` Docker images. Each matrix entry pairs a stack image
with the pipelines written for it. A weekly scheduled run tries all of them on
``al9-w_latest`` to warn about changes coming in the stack. The workflow can
also be started by hand with any image tag.

To support a new stack release, add a matrix entry with its image tag and the
pipelines that use it.

Documentation
-------------

These pages are in ``docs/`` and are published at
https://obs-vista.readthedocs.io (Read the Docs project ``obs-vista``,
configured by ``.readthedocs.yaml``). The ``docs`` workflow
(``.github/workflows/docs.yml``) builds them on every pull request that
changes them, and after each push to ``master`` asks Read the Docs to rebuild
the ``latest`` version. That needs a Read the Docs API token in the
``READTHEDOCS_TOKEN`` repository secret.

The pages are plain reStructuredText and build without the Pipelines:

.. code-block:: bash

   pip install -r docs/requirements.txt
   sphinx-build -W docs docs/_build/html
