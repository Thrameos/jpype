# *****************************************************************************
#
#   Licensed under the Apache License, Version 2.0 (the "License");
#   you may not use this file except in compliance with the License.
#   You may obtain a copy of the License at
#
#       http://www.apache.org/licenses/LICENSE-2.0
#
#   Unless required by applicable law or agreed to in writing, software
#   distributed under the License is distributed on an "AS IS" BASIS,
#   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#   See the License for the specific language governing permissions and
#   limitations under the License.
#
#   See NOTICE file for details.
#
# *****************************************************************************
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pytest
import subrun


def _startAndReport():
    """Runs in a child: start the JVM like a test class does, report it."""
    import jpype
    subrun.startJVM("test_subrun.Probe", convertStrings=False)
    bean = jpype.JClass("java.lang.management.ManagementFactory")
    return [str(i) for i in bean.getRuntimeMXBean().getInputArguments()]


def _inChild(function):
    client = subrun.Client()
    try:
        return client.execute(function)
    finally:
        client.stop()


class SubrunJVMOptionsTestCase(unittest.TestCase):
    """The JVM of a subrun child is started like the one of the tests."""

    def testPublishedOptionsReachTheChild(self):
        import jpype
        # Markers the pytest process of this run need not have used.
        args = [jpype.getDefaultJVMPath(), "-ea", "-Xmx48M", "-Xcheck:jni"]
        with mock.patch.dict(os.environ):
            subrun.publishJVMOptions(args, {"convertStrings": True})
            seen = _inChild(_startAndReport)
        self.assertIn("-Xmx48M", seen)
        self.assertIn("-Xcheck:jni", seen)

    def testWithoutPublishedOptionsTheChildGetsAssertions(self):
        with mock.patch.dict(os.environ):
            os.environ.pop(subrun.OPTIONS_ENV, None)
            seen = _inChild(_startAndReport)
        self.assertIn("-ea", seen)
        self.assertNotIn("-Xcheck:jni", seen)

    def testChildWritesItsOwnCoverageFile(self):
        import jpype
        lib = Path(__file__).parent / "../../lib"
        jar = (lib / "org.jacoco.agent-0.8.5-runtime.jar").resolve()
        classes = (Path(__file__).parent / "../classes").resolve()
        if not jar.exists():
            raise unittest.SkipTest("JaCoCo agent not available")
        with tempfile.TemporaryDirectory() as tmp:
            agent = ("-javaagent:%s=destfile=%s/jacoco.exec,includes=org.jpype.*"
                     % (jar, tmp))
            args = [jpype.getDefaultJVMPath(), "-ea", agent,
                    "-Djava.class.path=%s" % classes]
            with mock.patch.dict(os.environ):
                subrun.publishJVMOptions(args, {})
                _inChild(_startAndReport)
            self.assertTrue((Path(tmp) / "jacoco-test_subrun.Probe.exec").exists())
            self.assertFalse((Path(tmp) / "jacoco.exec").exists())


@subrun.TestCase
class MarkedTestCase(unittest.TestCase):
    @pytest.mark.skipif(False, reason="carried to pytest")
    def testMarked(self):
        pass

    def testUnmarked(self):
        pass


class SubrunMarksTestCase(unittest.TestCase):
    """Marks on the test functions of a subrun class reach pytest."""

    def testMarkOfTestFunctionIsCollected(self):
        marks = [m.name for m in getattr(MarkedTestCase.testMarked, "pytestmark", [])]
        self.assertEqual(marks, ["skipif"])

    def testUnmarkedFunctionHasNoMark(self):
        self.assertFalse(hasattr(MarkedTestCase.testUnmarked, "pytestmark"))


@subrun.TestCase(timeout=45)
class TimeoutTestCase(unittest.TestCase):
    """Has no tests; only its decorator is looked at."""


class SubrunTimeoutTestCase(unittest.TestCase):
    """A class can ask for a longer wait than the default of 20 seconds."""

    def testDefaultTimeout(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("JPYPE_SUBRUN_TIMEOUT", None)
            client = subrun.Client()
            try:
                self.assertEqual(client.timeout, 20.0)
            finally:
                client.stop()

    def testTimeoutOfTheDecoratorReachesTheClient(self):
        TimeoutTestCase.setUpClass()
        try:
            self.assertEqual(TimeoutTestCase._client.timeout, 45.0)
        finally:
            TimeoutTestCase._client.stop()
