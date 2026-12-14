"""Ingest tests: raws with obs_base's IngestTestBase, then confidence maps.

The test files in tests/data are a real CASU stacked pawprint and its
confidence map with the images shrunk to 64x64 (see make_fixtures.py).
"""
import os
import shutil
import tempfile
import unittest

import lsst.utils.tests
from click.testing import CliRunner
from lsst.afw.image import FilterLabel
from lsst.daf.butler import Butler, DataCoordinate, DimensionUniverse
from lsst.obs.base import RawIngestConfig, RawIngestTask
from lsst.obs.base.ingest_tests import IngestTestBase

from lsstuk.obs.vista import VIRCAM, ingest_confidence
from lsstuk.obs.vista.cli.cmd import ingest_confidence as ingest_confidence_cmd

# The instrument needs a configuration profile, though ingest does not use it
os.environ.setdefault("OBS_VISTA_PROFILE", "HSC")

TESTDIR = os.path.abspath(os.path.dirname(__file__))
RAW = os.path.join(TESTDIR, "data", "v20121122_00088_st_small.fit")
CONFIDENCE = os.path.join(TESTDIR, "data", "v20121122_00088_st_conf_small.fit")
EXPOSURE = 658653
UNIVERSE = DimensionUniverse()


class VircamIngestTestCase(IngestTestBase, lsst.utils.tests.TestCase):

    instrumentClassName = "lsstuk.obs.vista.VIRCAM"
    ingestDir = TESTDIR
    file = RAW
    dataIds = [dict(instrument="VIRCAM", exposure=EXPOSURE, detector=d) for d in range(1, 17)]
    filterLabel = FilterLabel(band="K", physical="VIRCAM-Ks")
    curatedCalibrationDatasetTypes = ("camera",)
    visits = {
        DataCoordinate.standardize(instrument="VIRCAM", visit=EXPOSURE, universe=UNIVERSE): [
            DataCoordinate.standardize(instrument="VIRCAM", exposure=EXPOSURE, universe=UNIVERSE)
        ]
    }

    def checkRepo(self, files=None):
        # Read a full raw: the image, detector and filter
        with Butler.from_config(self.root, run=self.outputRun) as butler:
            raw = butler.get("raw", instrument="VIRCAM", exposure=EXPOSURE, detector=10)
            self.assertEqual(raw.getDetector().getName(), "ccd10")
            self.assertEqual(raw.getFilter(), self.filterLabel)
            self.assertEqual(raw.image.array.shape, (64, 64))


class ConfidenceIngestTestCase(lsst.utils.tests.TestCase):

    def setUp(self):
        self.root = tempfile.mkdtemp(dir=TESTDIR)
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        Butler.makeRepo(self.root)
        with Butler.from_config(self.root, writeable=True) as butler:
            VIRCAM().register(butler.registry)
        butler = Butler.from_config(self.root, run="VIRCAM/raw/all")
        RawIngestTask(config=RawIngestConfig(), butler=butler).run([RAW], run="VIRCAM/raw/all")

    def test_ingest_confidence(self):
        refs = ingest_confidence(self.root, [CONFIDENCE], transfer="direct")
        self.assertEqual(len(refs), 16)
        with Butler.from_config(self.root, collections="VIRCAM/confidence") as butler:
            conf = butler.get("confidence", instrument="VIRCAM", exposure=EXPOSURE, detector=3)
            self.assertEqual(conf.image.array.shape, (64, 64))
            self.assertTrue((conf.image.array == 100).all())
        # A second ingest of the same files fails rather than duplicating
        with self.assertRaises(Exception):
            ingest_confidence(self.root, [CONFIDENCE], transfer="direct")

    def test_no_files(self):
        with tempfile.TemporaryDirectory(dir=TESTDIR) as empty:
            self.assertEqual(ingest_confidence(self.root, [empty]), [])

    def test_cli(self):
        result = CliRunner().invoke(ingest_confidence_cmd, [self.root, CONFIDENCE, "-t", "direct",
                                                            "--output-run", "conf/test"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Ingested 16 confidence maps into conf/test", result.output)


def setup_module(module):
    lsst.utils.tests.init()


if __name__ == "__main__":
    lsst.utils.tests.init()
    unittest.main()
