"""Check that the pipelines and their config overrides load against the installed stack.

Each subset defined in an obs_vista pipeline file (step1, step2, ...) is built
as it would be run, e.g. ``pipetask run -p DRP.yaml#step1``. Building a subset's
graph imports its tasks and applies the config files in config/<profile>, so
renamed or removed tasks and config fields in a new stack release show up here.
Neither the whole pipeline nor the subsets inherited from drp_pipe (such as
processCcd) are built: they use the standard ``isr`` task, to which the
VircamIsrTask overrides in config/<profile>/isr.py do not apply.

Pipelines target particular stack releases, so the workflow says which to test
with ``OBS_VISTA_TEST_PIPELINES="DRP.yaml:HSC,DRP-DP1.yaml:ComCam"``
(pipeline file and config profile). Without it, PIPELINES below is used.
"""
import os
import unittest
from unittest import mock

import lsst.utils.tests
import yaml
from lsst.pipe.base import Pipeline
from lsst.utils import getPackageDir

# Pipeline file and the config profile it is run with
PIPELINES = [
    ("DRP.yaml", "HSC"),
    ("DRP-DP1.yaml", "ComCam"),
]


def pipelines_to_test():
    spec = os.environ.get("OBS_VISTA_TEST_PIPELINES")
    if not spec:
        return PIPELINES
    return [tuple(item.split(":")) for item in spec.split(",") if item.strip()]


class PipelineTestCase(lsst.utils.tests.TestCase):

    def test_subsets_build(self):
        for name, profile in pipelines_to_test():
            path = os.path.join(getPackageDir("obs_vista"), "pipelines", name)
            with open(path) as f:
                subsets = list(yaml.safe_load(f).get("subsets", {}))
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
