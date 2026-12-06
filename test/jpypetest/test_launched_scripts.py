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
import subprocess
import sys
import unittest


_HERE = os.path.dirname(os.path.abspath(__file__))


class LaunchedScriptTestCase(unittest.TestCase):
    """Runs the launched_script_*.py smoke tests, each in its own
    interpreter.  They start the JVM themselves and check state (such as
    the lazy SPI registrations still being pending) that is only
    meaningful in a process where nothing else has touched the bridge yet.
    """

    def _run(self, name):
        script = os.path.join(_HERE, name)
        result = subprocess.run([sys.executable, script],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                cwd=_HERE, timeout=120)
        out = result.stdout.decode("utf-8", "replace")
        err = result.stderr.decode("utf-8", "replace")
        self.assertEqual(result.returncode, 0, out + err)
        self.assertIn("%s: all checks passed" % name, out, out + err)
        return out

    def testIo(self):
        out = self._run("launched_script_io.py")
        self.assertIn("OK: raw JObject(pyBytesIO, java.io.InputStream)", out)

    def testLazySpi(self):
        out = self._run("launched_script_lazy_spi.py")
        self.assertIn("OK: _lazy_pending was drained after resolution", out)

    def testNoLoggingConfigFromWorkingDirectory(self):
        # A file named logging.jpype in the working directory is not picked
        # up as the JVM's logging configuration.
        import tempfile
        code = ("import jpype\n"
                "jpype.startJVM()\n"
                "mx = jpype.JClass('java.lang.management.ManagementFactory').getRuntimeMXBean()\n"
                "print([str(a) for a in mx.getInputArguments() if 'logging.config' in str(a)])\n")
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "logging.jpype"), "w") as f:
                f.write(".level=ALL\n")
            result = subprocess.run([sys.executable, "-c", code],
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    cwd=tmp, timeout=120)
        out = result.stdout.decode("utf-8", "replace")
        err = result.stderr.decode("utf-8", "replace")
        self.assertEqual(result.returncode, 0, out + err)
        self.assertEqual(out.strip().splitlines()[-1], "[]", out + err)
