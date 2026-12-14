obs_vista
=========

``obs_vista`` lets the `LSST Science Pipelines <https://pipelines.lsst.io>`_
process imaging from VIRCAM, the near-infrared camera on ESO's VISTA telescope.
It describes the camera, reads the raw files and supplies the configuration
and pipelines needed to go from VISTA exposures to calibrated images, coadds
and multi-band catalogues.

Its main use is joint processing with optical data from the Vera C. Rubin
Observatory (DP1 and DP2) and Hyper Suprime-Cam. The VISTA Z, Y, J, H and K
bands are processed on the same sky map as the optical coadds, so objects can
be detected and measured consistently from the optical to 2.5 µm.

.. toctree::
   :maxdepth: 2
   :caption: Contents

   installation
   concepts
   vista
   running
   pipelines
   development

Where to go next
----------------

* New to the Science Pipelines? Read :doc:`concepts` first. It explains the
  Butler, collections, dimensions and pipelines in terms of VISTA data.
* Ready to process data? :doc:`installation`, then :doc:`running`.
* Choosing a pipeline? See :doc:`pipelines` for DRP, DP1 and DP2 and the stack
  releases they need.

The code is on GitHub at https://github.com/lsst-uk/obs_vista.
