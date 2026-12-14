"""Check that the pipelines and their config overrides load against the installed stack.

Building the pipeline graph imports every task and applies every config file in
config/<profile>, so renamed or removed config fields in a new stack release
show up here.
"""
import os
import unittest
from unittest import mock

import lsst.utils.tests
from lsst.pipe.base import Pipeline
from lsst.utils import getPackageDir

# Pipeline file and the config profile it is run with
PIPELINES = [
    ("DRP.yaml", "HSC"),
    ("DRP-DP1.yaml", "ComCam"),
]


class PipelineTestCase(lsst.utils.tests.TestCase):

    def test_pipelines_build(self):
        for name, profile in PIPELINES:
            with self.subTest(pipeline=name, profile=profile):
                path = os.path.join(getPackageDir("obs_vista"), "pipelines", name)
                with mock.patch.dict(os.environ, {"OBS_VISTA_PROFILE": profile}):
                    graph = Pipeline.from_uri(path).to_graph()
                self.assertIn("vircamIsr", graph.tasks)


def setup_module(module):
    lsst.utils.tests.init()


if __name__ == "__main__":
    lsst.utils.tests.init()
    unittest.main()
