
"""Butler Formatters for Vista raw data.
"""


import lsst.afw.fits
import lsst.afw.image
import lsst.log
from lsst.obs.base import FitsRawFormatterBase
from lsst.obs.base.utils import InitialSkyWcsError
from lsst.afw.image import ImageU, bboxFromMetadata
from lsst.afw.geom import makeSkyWcs, makeFlippedWcs
from lsst.afw.math import flipImage
from lsst.geom import Point2D

import astro_metadata_translator
from astro_metadata_translator import fix_header, merge_headers

import logging
log = logging.getLogger("fitsRawFormatter")

from ._instrument import VIRCAM
from .vircamFilters import VIRCAM_FILTER_DEFINITIONS
from .translators import VircamTranslator


__all__ = ("VircamRawFormatter",)


# The mapping of detector id to HDU in the CASU files (1-indexed, as the
# detectors). We try this first before scanning the HDUs.
detector_to_hdu = {
    1: 1,
    2: 2,
    3: 3,
    4: 4,
    5: 5,
    6: 6,
    7: 7,
    8: 8,
    9: 9,
    10: 10,
    11: 11,
    12: 12,
    13: 13,
    14: 14,
    15: 15,
    16: 16,
}


class VircamRawFormatter(FitsRawFormatterBase):
    """Butler Formatters for VIRCAM raw data.

    This is built on examples from obs_decam, obs_subaru, and obs_necam

    """


    translatorClass = VircamTranslator
    filterDefinitions = VIRCAM_FILTER_DEFINITIONS

    #This is set in base class as False
    wcsFlipX = True

    FLIP_LR = False
    FLIP_TB = False

    def getDetector(self, id):
        return VIRCAM().getCamera()[id]

    def makeWcs(self, visitInfo, detector):
        """Create the initial SkyWcs of a raw exposure.

        The WCS is built from the boresight and rotation angle in the
        VisitInfo and the camera geometry. The CASU header WCS is always
        read, so that its keywords are stripped from the metadata, but it is
        only returned if ``useMetadataWcs`` is set in the code.

        Parameters
        ----------
        visitInfo : `~lsst.afw.image.VisitInfo`
            The information about the telescope boresight and camera
            orientation angle for this exposure.
        detector : `~lsst.afw.cameraGeom.Detector`
            The detector used to acquire this exposure.
        Returns
        -------
        skyWcs : `~lsst.afw.geom.SkyWcs`
            Reversible mapping from pixel coordinates to sky coordinates.
        Raises
        ------
        InitialSkyWcsError
            Raised if there is an error generating the SkyWcs, chained from the
            lower-level exception if available.
        """
        #Setting this to True improves the WCS but is very slow due to downloading objs
        useMetadataWcs=False
        if not self.isOnSky():
            # This is not an on-sky observation
            return None

        skyWcs = self._createSkyWcsFromMetadata()

        if useMetadataWcs:
            msg = "VIRCAM camera geom not used. Defaulting to metadata-based SkyWcs."
            log.warning(msg)
            if skyWcs is None:
                raise InitialSkyWcsError(
                    "Failed to create both metadata and boresight-based SkyWcs."
                    "See warnings in log messages for details.")
            return skyWcs
        else:
            return self.makeRawSkyWcsFromBoresight(visitInfo.getBoresightRaDec(),
                                               visitInfo.getBoresightRotAngle(),
                                               detector)

    def _scanHdus(self, filename, detectorId):
        """Scan through a file for the HDU containing data from one detector.
        Parameters
        ----------
        filename : `str`
            The file to search through.
        detectorId : `int`
            The detector id to search for.
        Returns
        -------
        index : `int`
            The index of the HDU with the requested data.
        metadata: `lsst.daf.base.PropertyList`
            The metadata read from the header for that detector id.
        Raises
        ------
        ValueError
            Raised if detectorId is not found in any of the file HDUs
        """
        log = lsst.log.Log.getLogger("VircamRawFormatter")
        log.debug("Did not find detector=%s at expected HDU=%s in %s: scanning through all HDUs.",
                  detectorId,
                  detectorId, detector_to_hdu[detectorId],
                  filename)

        fitsData = lsst.afw.fits.Fits(filename, 'r')
        # NOTE: The primary header (HDU=0) does not contain detector data.
        for i in range(1, fitsData.countHdus()):
            fitsData.setHdu(i)
            metadata = fitsData.readMetadata()
            if metadata['ESO DET CHIP NO'] == detectorId:
                return i, metadata
        else:
            raise ValueError(f"Did not find detectorId={detectorId} as CCDNUM in any HDU of {filename}.")

    def _determineHDU(self, detectorId):
        """Determine the correct HDU number for a given detector id.
        Parameters
        ----------
        detectorId : `int`
            The detector id to search for.
        Returns
        -------
        index : `int`
            The index of the HDU with the requested data.
        metadata : `lsst.daf.base.PropertyList`
            The metadata read from the header for that detector id.
        Raises
        ------
        ValueError
            Raised if detectorId is not found in any of the file HDUs
        """
        filename = self._reader_path
        try:
            index = detector_to_hdu[detectorId]
            metadata = lsst.afw.fits.readMetadata(filename, index)
            if metadata['ESO DET CHIP NO'] != detectorId:
                # the detector->HDU mapping is different in this file: try scanning
                return self._scanHdus(filename, detectorId)
            else:
                fitsData = lsst.afw.fits.Fits(filename, 'r')
                fitsData.setHdu(index)
                return index, metadata
        except lsst.afw.fits.FitsError:
            # if the file doesn't contain all the HDUs of "normal" files, try scanning
            return self._scanHdus(filename, detectorId)

    def readMetadata(self):
        """Read all header metadata directly into a PropertyList.
        Specialist version since some of our data does not
        set INHERIT=T so we have to merge the headers manually.
        Returns
        -------
        metadata : `~lsst.daf.base.PropertyList`
            Header metadata.
        """
        file = self.file_descriptor.location.path
        phdu = lsst.afw.fits.readMetadata(file, 0)
        index, md = self._determineHDU(self.data_id['detector'])
        if "INHERIT" in phdu:
            # Trust the inheritance flag
            return super().readMetadata()

        # Merge ourselves
        md = merge_headers([phdu, md],
                           mode="overwrite")
        astro_metadata_translator.fix_header(md,translator_class=VircamTranslator)
        return md

    def _createSkyWcsFromMetadata(self):
        # We need to know which direction the chip is "flipped" in order to
        # make a sensible WCS from the header metadata.
        wcs = makeSkyWcs(self.metadata, strip=True)
        dimensions = bboxFromMetadata(self.metadata).getDimensions()
        center = Point2D(dimensions/2.0)
        return wcs #makeFlippedWcs(wcs, self.FLIP_LR, self.FLIP_TB, center)

    def readImage(self):
        index, metadata = self._determineHDU(self.data_id['detector'])
        image = lsst.afw.image.ImageF(self._reader_path, index)
        return flipImage(image, self.FLIP_LR, self.FLIP_TB)
