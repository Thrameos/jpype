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
"""Buffer export of a shared Java array while another export of it fails.

All buffer exports of an array share one counted view.  An export that finds
no view builds one outside the array's lock.  If building it fails, the export
has not counted itself, but the error path of getBuffer releases a count
anyway.  When another thread published its view in between, that count
belongs to the other thread: its memoryview is left pointing at memory that
was handed back to Java or freed.

Two ways to make building the view fail are used.  The injected tests use
_jpype.fault (instrumented builds only), which makes the next JNI call of that
name in the calling thread throw.  The out of memory test needs no
instrumentation: it limits the address space of the process so that only one
copy of a large rectangular array fits, and the copy made by a second thread
fails in operator new.  The exporters compare every buffer they obtain with
the known content of the array.

Runs in its own interpreter: the failure mode is memory corruption or a crash.
"""
import os
import subprocess
import sys
import unittest

import _jpype

_SCRIPT = r'''
import sys, threading, jpype, _jpype
duration, shape, inject = float(sys.argv[1]), sys.argv[2], sys.argv[3] == "inject"
jpype.startJVM()
if shape == "1d":
    arr = jpype.JArray(jpype.JInt)([0x55555555] * 64)
else:
    arr = jpype.JArray(jpype.JInt, 2)([[0x55555555] * 32] * 4)
expected = bytes(memoryview(arr))
assert len(expected) > 0
stop = threading.Event()
errors = []
thrown = [0]

def exporter():
    try:
        while not stop.is_set():
            mv = memoryview(arr)
            got = bytes(mv)
            mv.release()
            if got != expected:
                errors.append("export does not hold the array content: %r" % got[:24])
                stop.set()
    except BaseException as ex:
        errors.append(repr(ex))
        stop.set()

def failing():
    try:
        while not stop.is_set():
            # Fires in this thread only, and only if this thread builds a view.
            _jpype.fault("JPJavaFrame::GetIntArrayElements")
            try:
                mv = memoryview(arr)
            except BufferError:
                thrown[0] += 1
            else:
                mv.release()
            _jpype.fault(None)
    except BaseException as ex:
        errors.append(repr(ex))
        stop.set()

threads = [threading.Thread(target=exporter) for _ in range(3)]
if inject:
    threads.append(threading.Thread(target=failing))
for t in threads:
    t.start()
stop.wait(duration)
stop.set()
for t in threads:
    t.join(30)
print("failed exports:", thrown[0], flush=True)
assert not errors, errors[:3]
print("NO CRASH", flush=True)
'''

# A 64 MiB rectangular byte array exported by four threads, with room in the
# address space for one copy of it but not for two.
_OOM_SCRIPT = r'''
import sys, threading, time, resource, jpype
duration = float(sys.argv[1])
rows, cols = 4, 16 * 1024 * 1024
size = rows * cols
# The JVM must not need more address space itself once the limit is set:
# no JIT compiler arenas, a heap of fixed size, a collector without workers.
jpype.startJVM("-Xint", "-XX:+UseSerialGC", "-Xms256m", "-Xmx256m")
arr = jpype.JByte[rows, cols]
for i in range(rows):
    jpype.java.util.Arrays.fill(arr[i], 0x55)
expected = bytes([0x55]) * 128
stop = threading.Event()
go = threading.Event()
errors = []
failed = []

def exporter():
    count = 0
    go.wait()
    try:
        while not stop.is_set():
            try:
                mv = memoryview(arr)
            except BufferError:
                # The copy did not fit.  Try again, as a caller would.
                count += 1
                continue
            flat = mv.cast("B", (size,))
            got = flat[:64].tobytes() + flat[size - 64:].tobytes()
            flat.release()
            mv.release()
            if got != expected:
                errors.append("export does not hold the array content: %r" % got[:24])
                stop.set()
    except BaseException as ex:
        errors.append(repr(ex))
        stop.set()
    failed.append(count)

threads = [threading.Thread(target=exporter) for _ in range(4)]
for t in threads:
    t.start()
time.sleep(0.5)
with open("/proc/self/status") as fd:
    used = [int(l.split()[1]) for l in fd if l.startswith("VmSize")][0] * 1024
limit = used + size + size * 2 // 5
resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
go.set()
stop.wait(duration)
stop.set()
for t in threads:
    t.join(30)
print("failed exports:", sum(failed), flush=True)
assert not errors, errors[:3]
print("NO CRASH", flush=True)
'''


class ArrayExportErrorPathTest(unittest.TestCase):

    def run_script(self, script, *args):
        env = dict(os.environ)
        env.pop("CLASSPATH", None)
        result = subprocess.run([sys.executable, "-c", script] + list(args),
                                capture_output=True, text=True, timeout=120, env=env)
        output = (result.stdout + result.stderr)[-3000:]
        self.assertEqual(result.returncode, 0,
                         "crashed or failed (rc=%d):\n%s" % (result.returncode, output))

    @unittest.skipUnless(hasattr(_jpype, "fault"), "requires an instrumented build")
    def testPrimitiveExportWhileAnotherFails(self):
        self.run_script(_SCRIPT, "3", "1d", "inject")

    @unittest.skipUnless(hasattr(_jpype, "fault"), "requires an instrumented build")
    def testRectangularExportWhileAnotherFails(self):
        self.run_script(_SCRIPT, "3", "2d", "inject")

    @unittest.skipUnless(sys.platform == "linux", "needs RLIMIT_AS and /proc")
    def testRectangularExportWhileAnotherRunsOutOfMemory(self):
        self.run_script(_OOM_SCRIPT, "5")

    def testExportersAlone(self):
        # Control: without a failing export the exporters never see a bad buffer.
        self.run_script(_SCRIPT, "3", "1d", "plain")
        self.run_script(_SCRIPT, "3", "2d", "plain")
