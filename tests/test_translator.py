"""Tests of the VIRCAM metadata translator against real CASU headers.

The fixtures in tests/data are the merged primary and detector headers of
the stacked pawprint v20121122_00088_st.fit (VIDEO, Ks band), detectors 1
and 10.
"""
import os
import unittest

import astropy.units as u
import yaml
from astro_metadata_translator import ObservationInfo

from lsstuk.obs.vista.translators import VircamTranslator

DATA = os.path.join(os.path.dirname(__file__), "data")


def read_header(detector):
    with open(os.path.join(DATA, f"vircam_v20121122_00088_st_det{detector:02d}.yaml")) as f:
        return yaml.safe_load(f)


def translate(header):
    return ObservationInfo(header, translator_class=VircamTranslator, pedantic=True)


class VircamTranslatorTestCase(unittest.TestCase):

    def setUp(self):
        self.header = read_header(10)
        self.info = translate(self.header)

    def test_can_translate(self):
        self.assertTrue(VircamTranslator.can_translate(self.header))
        self.assertFalse(VircamTranslator.can_translate({**self.header, "INSTRUME": "HAWKI"}))
        self.assertFalse(VircamTranslator.can_translate({"TELESCOP": "VISTA"}))

    def test_identifiers(self):
        info = self.info
        self.assertEqual(info.instrument, "VIRCAM")
        self.assertEqual(info.telescope, "VISTA")
        self.assertEqual(info.exposure_id, 658653)
        self.assertEqual(info.visit_id, 658653)
        self.assertEqual(info.observation_id, "658653")
        self.assertEqual(info.observation_type, "science")
        self.assertEqual(info.detector_num, 10)
        # Must match the detector names in camera/vircam.yaml
        self.assertEqual(info.detector_name, "ccd10")
        self.assertEqual(info.detector_exposure_id, 65865310)

    def test_detectors_share_exposure(self):
        other = translate(read_header(1))
        self.assertEqual(other.exposure_id, self.info.exposure_id)
        self.assertEqual(other.detector_num, 1)
        self.assertEqual(other.detector_name, "ccd1")
        self.assertNotEqual(other.detector_exposure_id, self.info.detector_exposure_id)

    def test_filter(self):
        self.assertEqual(self.info.physical_filter, "VIRCAM-Ks")
        # Without the filter keywords, fall back to the name of the CASU flat
        header = {k: v for k, v in self.header.items() if k not in ("ESO INS FILT1 NAME", "FILTER")}
        self.assertEqual(translate(header).physical_filter, "VIRCAM-Ks")

    def test_time(self):
        info = self.info
        self.assertEqual(info.datetime_begin.isot, "2012-11-23T01:28:57.637")
        self.assertAlmostEqual(info.exposure_time.to_value(u.s), 10.0)
        self.assertAlmostEqual((info.datetime_end - info.datetime_begin).to_value(u.s), 10.0, places=3)

    def test_pointing(self):
        info = self.info
        # The CASU WCS reference point is close to the requested pointing
        self.assertAlmostEqual(info.tracking_radec.ra.deg, self.header["RA"], delta=0.1)
        self.assertAlmostEqual(info.tracking_radec.dec.deg, self.header["DEC"], delta=0.1)
        self.assertAlmostEqual(info.boresight_rotation_angle.deg, 0.008, places=6)

    def test_altaz_and_airmass(self):
        info = self.info
        # ESO TEL ALT is an altitude; ESO TEL AZ is measured from south
        self.assertAlmostEqual(info.altaz_begin.alt.deg, 61.399, places=6)
        self.assertAlmostEqual(info.altaz_begin.az.deg, (229.217 + 180) % 360, places=6)
        self.assertAlmostEqual(info.boresight_airmass, (1.139 + 1.136) / 2)
        # The airmass agrees with the altitude
        self.assertAlmostEqual(float(info.altaz_begin.secz), 1.139, delta=0.005)

    def test_location(self):
        location = self.info.location
        self.assertAlmostEqual(location.lat.deg, -24.6157, places=4)
        self.assertAlmostEqual(location.lon.deg, -70.3976, places=4)
        self.assertAlmostEqual(location.height.to_value(u.m), 2530.0)
        # The fallback when the header has no location
        header = {k: v for k, v in self.header.items() if not k.startswith("ESO TEL GEO")}
        self.assertAlmostEqual(translate(header).location.lat.deg, -24.6157, places=4)

    def test_environment(self):
        self.assertAlmostEqual(self.info.temperature.to_value(u.K), 286.66)


if __name__ == "__main__":
    unittest.main()
