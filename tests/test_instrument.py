"""Tests of the VIRCAM instrument, camera and filters (need the LSST Science Pipelines)."""
import csv
import os
import tempfile
import unittest
from unittest import mock

import lsst.utils.tests
from lsst.daf.butler import Butler
from lsst.utils import getPackageDir

from lsstuk.obs.vista import VIRCAM

PROFILES = ["HSC", "ComCam", "LSSTCam"]


def make_instrument(profile="HSC"):
    with mock.patch.dict(os.environ, {"OBS_VISTA_PROFILE": profile}):
        return VIRCAM()


class InstrumentTestCase(lsst.utils.tests.TestCase):

    def test_profiles(self):
        for profile in PROFILES:
            with self.subTest(profile=profile):
                instrument = make_instrument(profile)
                self.assertEqual(instrument.getName(), "VIRCAM")
                self.assertEqual(len(instrument.configPaths), 1)
                self.assertTrue(os.path.isdir(instrument.configPaths[0]))
        # Case-insensitive
        self.assertTrue(make_instrument("comcam").configPaths[0].endswith(os.path.join("config", "ComCam")))

    def test_profile_required(self):
        env = {k: v for k, v in os.environ.items() if k != "OBS_VISTA_PROFILE"}
        with mock.patch.dict(os.environ, env, clear=True):
            with self.assertRaises(RuntimeError):
                VIRCAM()
        with self.assertRaises(RuntimeError):
            make_instrument("nonsense")

    def test_camera(self):
        # The camera does not depend on the profile, and is only built once
        self.assertIs(VIRCAM.getCamera(), make_instrument("ComCam").getCamera())
        self.assertEqual(VIRCAM.translatorClass.__name__, "VircamTranslator")
        camera = VIRCAM.getCamera()
        self.assertEqual(len(camera), 16)
        self.assertEqual(sorted(detector.getId() for detector in camera), list(range(1, 17)))
        self.assertEqual(sorted(detector.getName() for detector in camera),
                         sorted(f"ccd{i}" for i in range(1, 17)))
        for detector in camera:
            self.assertEqual(len(detector), 1)  # one amplifier per detector
            self.assertGreater(detector.getBBox().getArea(), 2000 * 2000)

    def test_gains_match_table(self):
        with open(os.path.join(getPackageDir("obs_vista"), "camera", "gain.csv")) as f:
            gains = {int(row["id"]): float(row["Average"]) for row in csv.DictReader(f)}
        camera = make_instrument().getCamera()
        for detector in camera:
            with self.subTest(detector=detector.getName()):
                self.assertAlmostEqual(detector[0].getGain(), gains[detector.getId()], places=2)

    def test_filters(self):
        definitions = {f.physical_filter: f.band for f in VIRCAM.filterDefinitions}
        for physical, band in [("VIRCAM-Z", "Z"), ("VIRCAM-Y", "Y"), ("VIRCAM-J", "J"),
                               ("VIRCAM-H", "H"), ("VIRCAM-Ks", "K")]:
            self.assertEqual(definitions[physical], band)

    def test_register(self):
        with tempfile.TemporaryDirectory() as root:
            Butler.makeRepo(root)
            butler = Butler.from_config(root, writeable=True)
            make_instrument().register(butler.registry)
            detectors = list(butler.registry.queryDimensionRecords("detector", instrument="VIRCAM"))
            self.assertEqual(len(detectors), 16)
            filters = {r.name for r in butler.registry.queryDimensionRecords("physical_filter",
                                                                             instrument="VIRCAM")}
            self.assertTrue({"VIRCAM-J", "VIRCAM-H", "VIRCAM-Ks"} <= filters)
            # Registering again must be a no-op
            make_instrument().register(butler.registry)


def setup_module(module):
    lsst.utils.tests.init()


if __name__ == "__main__":
    lsst.utils.tests.init()
    unittest.main()
