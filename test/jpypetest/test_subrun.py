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
import unittest
from unittest import mock

import subrun


def _startAndReport():
    """Runs in a child: start the JVM like a test class does, report it."""
    import jpype
    subrun.startJVM(convertStrings=False)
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
