Installation
============

``obs_vista`` is an EUPS package that runs on top of the LSST Science
Pipelines. Install the Pipelines first, then set up ``obs_vista`` from a git
checkout.

1. Install the Science Pipelines
--------------------------------

Follow `Installing with lsstinstall
<https://pipelines.lsst.io/install/lsstinstall.html>`_. In a new, empty
directory:

.. code-block:: bash

   curl -OL https://ls.st/lsstinstall
   chmod u+x lsstinstall
   ./lsstinstall -T v29_2_0
   source loadLSST.sh
   eups distrib install -t v29_2_0 lsst_distrib
   setup lsst_distrib

Choose the release that matches the pipeline you want to run (see
:doc:`pipelines`): ``DRP.yaml`` and ``DRP-DP1.yaml`` need v29, and
``DRP-DP2.yaml`` needs a recent weekly (``w_latest``). Several releases can be
installed side by side in different directories.

In every new shell:

.. code-block:: bash

   source /path/to/lsst_stack/loadLSST.sh
   setup lsst_distrib

Alternatively, Rubin publishes the Pipelines as Docker images,
``ghcr.io/lsst/scipipe:al9-<tag>`` (for example ``al9-v29_2_0`` or
``al9-w_latest``). The tests use these images (see :doc:`development`).

2. Set up obs_vista
-------------------

Clone the repository anywhere and set it up from the checkout:

.. code-block:: bash

   git clone https://github.com/lsst-uk/obs_vista.git
   cd obs_vista
   setup -j -r .

``setup -r .`` declares the checkout to EUPS for this shell. ``-j`` sets up
only ``obs_vista`` itself, using the dependencies already set up by
``lsst_distrib``. Repeat it in every new shell, or give the path from
elsewhere: ``setup -j -r /path/to/obs_vista``.

The package needs no build step: ``ups/obs_vista.table`` puts ``python/`` on
the ``PYTHONPATH`` and sets ``OBS_VISTA_DIR``, which the pipelines use to find
their configuration.

3. Choose a configuration profile
---------------------------------

The VIRCAM instrument loads its task configuration from one of the
``config/<profile>`` directories. Choose it with the ``OBS_VISTA_PROFILE``
environment variable before running any ``butler`` or ``pipetask`` command:

.. code-block:: bash

   export OBS_VISTA_PROFILE=LSSTCam   # or HSC, ComCam

See :ref:`profiles` for what each profile is for. Without it, creating the
instrument fails with an error that asks you to set it.

4. Check the installation
-------------------------

Create a scratch Butler repository and register the instrument:

.. code-block:: bash

   butler create test_repo
   butler register-instrument test_repo lsstuk.obs.vista.VIRCAM
   butler query-dimension-records test_repo detector --where "instrument='VIRCAM'"

The last command should list the 16 VIRCAM detectors, ``ccd1`` to ``ccd16``.
