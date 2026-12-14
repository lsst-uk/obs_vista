"""Tests of the VIRCAM confidence-map variance in VircamIsrTask."""
import os
import unittest
from unittest import mock

import numpy as np

import lsst.afw.image as afwImage
import lsst.utils.tests

from lsstuk.obs.vista import VIRCAM, VircamIsrConfig, VircamIsrTask


class ConfidenceVarianceTestCase(lsst.utils.tests.TestCase):

    def setUp(self):
        with mock.patch.dict(os.environ, {"OBS_VISTA_PROFILE": "HSC"}):
            self.detector = VIRCAM().getCamera()[1]
        shape = (20, 30)
        self.exposure = afwImage.ExposureF(shape[1], shape[0])
        self.exposure.image.array[:] = 500.0
        self.exposure.setDetector(self.detector)
        self.exposure.getMetadata().set("NICOMB", 7)
        self.exposure.getMetadata().set("SKYLEVEL", 1000.0)
        self.confidence = afwImage.ExposureF(shape[1], shape[0])
        conf = np.full(shape, 100.0, dtype=np.float32)
        conf[0, :5] = 0.0     # no data (flipped into the last row by the task)
        conf[1, :5] = 10.0    # low confidence
        self.confidence.image.array[:] = conf
        self.task = VircamIsrTask(config=VircamIsrConfig())

    def test_variance(self):
        self.task.vircamUpdateVariance(self.exposure, confidence=self.confidence)
        var = self.exposure.variance.array
        mask = self.exposure.mask
        self.assertTrue(np.isfinite(var).all())

        amp = self.detector.getAmplifiers()[0]
        gain, read_noise = amp.getGain(), amp.getReadNoise()
        n = 7.0  # full confidence
        expected = ((1 + n) / n * read_noise**2 + 500.0 / gain + 1000.0 / (n * gain)) / n
        self.assertAlmostEqual(var[5, 10], expected, places=3)

        # The confidence map is flipped in both axes to match the image
        no_data = np.zeros_like(var, dtype=bool)
        no_data[-1, -5:] = True
        bad = mask.getPlaneBitMask("BAD")
        nodata_bit = mask.getPlaneBitMask("NO_DATA")
        self.assertTrue(np.all(var[no_data] == self.task.config.noDataVariance))
        self.assertTrue(np.all(mask.array[no_data] & nodata_bit))
        self.assertTrue(np.all(mask.array[-2, -5:] & bad))  # confidence 10 < 20
        self.assertFalse(np.any(mask.array[~no_data] & nodata_bit))


def setup_module(module):
    lsst.utils.tests.init()


if __name__ == "__main__":
    lsst.utils.tests.init()
    unittest.main()
