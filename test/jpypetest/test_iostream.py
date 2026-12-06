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
import io
import os
import threading
import time
import zipfile

from jpype import JArray, JByte, JClass
import common


class _Failing(io.BufferedIOBase):
    def readable(self):
        return True

    def writable(self):
        return True

    def read1(self, size=-1):
        raise OSError("device gone")

    read = read1

    def write(self, b):
        raise OSError("device gone")


class IOStreamConversionTestCase(common.JPypeTestCase):
    """A Python binary stream passed where Java takes an InputStream or
    OutputStream."""

    def setUp(self):
        common.JPypeTestCase.setUp(self)
        self.IOException = JClass("java.io.IOException")
        self.Pushback = JClass("java.io.PushbackInputStream")
        self.Buffered = JClass("java.io.BufferedOutputStream")

    def testClosingJavaStreamKeepsPythonStream(self):
        # ZipOutputStream.close() closes the stream under it; the archive
        # must stay readable in the caller's BytesIO.
        buf = io.BytesIO()
        zos = JClass("java.util.zip.ZipOutputStream")(buf)
        zos.putNextEntry(JClass("java.util.zip.ZipEntry")("a.txt"))
        zos.write(JArray(JByte)(b"hello"))
        zos.closeEntry()
        zos.close()
        self.assertFalse(buf.closed)
        with zipfile.ZipFile(io.BytesIO(buf.getvalue())) as z:
            self.assertEqual(z.read("a.txt"), b"hello")

        source = io.BytesIO(b"abc")
        ins = self.Pushback(source)
        self.assertEqual(ins.read(), ord("a"))
        ins.close()
        self.assertFalse(source.closed)
        with self.assertRaises(self.IOException):
            ins.read()

    def testReadsInBulk(self):
        data = bytes(range(256)) * 4096   # 1 MB
        start = time.perf_counter()
        out = self.Pushback(io.BytesIO(data)).readAllBytes()
        elapsed = time.perf_counter() - start
        self.assertEqual(bytes(out), data)
        # One call into Python per chunk, not per byte (about 30 s before).
        self.assertLess(elapsed, 5.0)

    def testReadReturnsWhatIsAvailable(self):
        # InputStream.read(byte[]) blocks only until some bytes are there.
        r, w = os.pipe()
        reader = os.fdopen(r, "rb")
        try:
            os.write(w, b"abc")
            ins = self.Pushback(reader)
            arr = JArray(JByte)(100)
            result = []

            def run():
                result.append(ins.read(arr))
            t = threading.Thread(target=run, daemon=True)
            t.start()
            t.join(10)
            blocked = t.is_alive()
        finally:
            os.close(w)
            t.join(10)
            reader.close()
        self.assertFalse(blocked, "read waited for a full buffer")
        self.assertEqual(result, [3])
        self.assertEqual(bytes(arr[0:3]), b"abc")

    def testPythonErrorsAreIOExceptions(self):
        with self.assertRaises(self.IOException):
            self.Pushback(_Failing()).read()
        out = self.Buffered(_Failing())
        out.write(1)
        with self.assertRaises(self.IOException):
            out.flush()


class TextReaderTestCase(common.JPypeTestCase):

    def testReaderReturnsAvailableLine(self):
        # A Reader over a pipe returns a line once it is there, without
        # waiting for the buffer to fill or the pipe to close.
        r, w = os.pipe()
        rf = os.fdopen(r, 'r')
        wf = os.fdopen(w, 'w')
        closed = threading.Event()
        done = threading.Event()

        def closer():
            done.wait(10)
            closed.set()
            wf.close()
        t = threading.Thread(target=closer)
        try:
            wf.write('hello\n')
            wf.flush()
            t.start()
            rd = (JClass('python.io.PyTextIOWrapper') @ rf).asReader()
            line = JClass('java.io.BufferedReader')(rd).readLine()
            returned_first = not closed.is_set()
            done.set()
            t.join()
            self.assertEqual(line, 'hello')
            self.assertTrue(returned_first)
        finally:
            done.set()
            if t.is_alive():
                t.join()
            rf.close()

    def testSurrogatePairsReadWhole(self):
        text = '\U0001F600 hi\n'
        r = JClass('java.io.StringReader')(text).toPython()
        self.assertEqual(r.readline(), text)
        r = JClass('java.io.StringReader')('\U0001F600x').toPython()
        self.assertEqual(r.read(1), '\U0001F600')
        self.assertEqual(r.read(), 'x')
