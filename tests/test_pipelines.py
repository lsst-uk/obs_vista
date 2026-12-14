"""Check that the pipelines and their config overrides load against the installed stack.

Each labelled subset (step1, step2, ...) is built as it would be run, e.g.
``pipetask run -p DRP.yaml#step1``. Building a subset's graph imports its tasks
and applies the config files in config/<profile>, so renamed or removed tasks
and config fields in a new stack release show up here. The whole pipeline is
not built: it also contains the standard ``isr`` task, to which the
VircamIsrTask overrides in config/<profile>/isr.py do not apply.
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

    def test_subsets_build(self):
        for name, profile in PIPELINES:
            path = os.path.join(getPackageDir("obs_vista"), "pipelines", name)
            subsets = Pipeline.from_uri(path)._pipelineIR.labeled_subsets
            self.assertIn("step1", subsets)
            for subset in subsets:
                with self.subTest(pipeline=name, profile=profile, subset=subset):
                    with mock.patch.dict(os.environ, {"OBS_VISTA_PROFILE": profile}):
                        graph = Pipeline.from_uri(f"{path}#{subset}").to_graph()
                    self.assertGreater(len(graph.tasks), 0)
                    if subset == "step1":
                        self.assertIn("vircamIsr", graph.tasks)


def setup_module(module):
    lsst.utils.tests.init()


if __name__ == "__main__":
    lsst.utils.tests.init()
    unittest.main()
