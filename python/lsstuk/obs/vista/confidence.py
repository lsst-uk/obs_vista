"""Ingest CASU confidence maps into a Butler repository."""

__all__ = ("CONFIDENCE_DATASET_TYPE", "CONFIDENCE_DIMENSIONS", "confidence_files", "confidence_data_ids",
           "ingest_confidence")

import glob
import logging
import os

from astropy.io import fits

from lsst.daf.butler import Butler, DatasetRef, DatasetType, FileDataset
from lsst.daf.butler.registry import DataIdValueError

from .rawFormatter import VircamRawFormatter

log = logging.getLogger(__name__)

CONFIDENCE_DATASET_TYPE = "confidence"
CONFIDENCE_DIMENSIONS = ("instrument", "exposure", "detector")
"""Dimensions of the ``confidence`` dataset type, as used by VircamIsrTask."""


def confidence_files(locations):
    """CASU confidence maps (``*_conf.fit*``) in files and directories.

    Parameters
    ----------
    locations : iterable of `str`
        Files, directories (searched recursively) or glob patterns.

    Returns
    -------
    files : `list` [`str`]
        Sorted paths.
    """
    files = set()
    for location in locations:
        if os.path.isdir(location):
            files.update(glob.glob(os.path.join(location, "**", "*_conf*.fit*"), recursive=True))
        else:
            files.update(glob.glob(location) or [location])
    return sorted(files)


def confidence_data_ids(path):
    """The exposure and detector of each extension of a confidence map.

    CASU confidence maps have the same headers as the images they belong to,
    so each detector extension gives its exposure number (``ESO DET EXP NO``)
    and detector (``ESO DET CHIP NO``).

    Returns
    -------
    data_ids : `list` [`tuple` [`int`, `int`]]
        ``(exposure, detector)`` pairs.
    """
    data_ids = []
    with fits.open(path) as hdul:
        primary = hdul[0].header
        for hdu in hdul[1:]:
            header = hdu.header
            if "ESO DET CHIP NO" not in header:
                continue
            exposure = header.get("ESO DET EXP NO", primary.get("ESO DET EXP NO"))
            data_ids.append((int(exposure), int(header["ESO DET CHIP NO"])))
    return data_ids


def ingest_confidence(repo, locations, run="VIRCAM/confidence", transfer="auto", instrument="VIRCAM"):
    """Ingest CASU confidence maps for raws already in the repository.

    The ``confidence`` dataset type is registered if needed. Each detector of
    each file becomes one dataset, read with `VircamRawFormatter`. The raws
    must be ingested first, so that their exposures exist; maps of unknown
    exposures are skipped with a warning.

    Parameters
    ----------
    repo : `str`
        Butler repository.
    locations : iterable of `str`
        Confidence map files, directories or glob patterns.
    run : `str`
        RUN collection to ingest into.
    transfer : `str`
        Transfer mode, as for ``butler ingest-raws``.
    instrument : `str`
        Instrument name.

    Returns
    -------
    refs : `list` [`lsst.daf.butler.DatasetRef`]
        The datasets ingested.
    """
    butler = Butler.from_config(repo, writeable=True)
    dataset_type = DatasetType(CONFIDENCE_DATASET_TYPE, CONFIDENCE_DIMENSIONS, "ExposureF",
                               universe=butler.dimensions)
    butler.registry.registerDatasetType(dataset_type)

    datasets = []
    for path in confidence_files(locations):
        refs = []
        for exposure, detector in confidence_data_ids(path):
            try:
                data_id = butler.registry.expandDataId(instrument=instrument, exposure=exposure,
                                                       detector=detector)
            except (DataIdValueError, LookupError):
                log.warning("Skipping %s detector %d: exposure %d is not in the repository",
                            path, detector, exposure)
                continue
            refs.append(DatasetRef(dataset_type, data_id, run=run))
        if refs:
            datasets.append(FileDataset(path=os.path.abspath(path), refs=refs,
                                        formatter=VircamRawFormatter))
    if not datasets:
        log.warning("No confidence maps to ingest")
        return []
    butler.registry.registerRun(run)
    butler.ingest(*datasets, transfer=transfer)
    refs = [ref for dataset in datasets for ref in dataset.refs]
    log.info("Ingested %d confidence maps from %d files into %s", len(refs), len(datasets), run)
    return refs
