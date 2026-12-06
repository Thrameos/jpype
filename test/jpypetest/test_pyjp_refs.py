# *****************************************************************************
#
#   Licensed under the Apache License, Version 2.0 (the "License");
#   you may not use this file except in compliance with the License.
#   You may obtain a copy of the License at
#
#          http://www.apache.org/licenses/LICENSE-2.0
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
"""Error-path and reference-ownership checks for the C extension."""
import sys
import sysconfig

import _jpype
import jpype
from jpype.types import JArray, JBoolean
import common


class _ProbeMe:
    def __len__(self):
        return 0

    def __getitem__(self, i):
        raise IndexError(i)


class _BadBool:
    def __bool__(self):
        raise ValueError("no truth value")


class PyJPRefsTestCase(common.JPypeTestCase):

    def testProbeCacheHitDoesNotLeak(self):
        obj = _ProbeMe()
        first = _jpype.probe(obj)
        cached = _jpype._cache[_ProbeMe]
        del first
        before = sys.getrefcount(cached)
        for _ in range(100):
            _jpype.probe(obj)
        self.assertEqual(sys.getrefcount(cached), before)

    def testProbeSubclassCheckRaises(self):
        # An ABC subclass whose __subclasscheck__ raises makes
        # issubclass(Target, Sequence) raise; the probe must pass the
        # error on instead of treating it as a match.
        import collections.abc

        class Target:
            pass

        class BadMeta(type(collections.abc.Sequence)):
            def __subclasscheck__(cls, sub):
                if sub is Target:
                    raise RuntimeError("subclass check failed")
                return super().__subclasscheck__(sub)

        class Bad(collections.abc.Sequence, metaclass=BadMeta):
            pass

        with self.assertRaisesRegex(RuntimeError, "subclass check failed"):
            _jpype.probe(Target())
        PyObject = jpype.JClass("python.lang.PyObject")
        with self.assertRaisesRegex(RuntimeError, "subclass check failed"):
            PyObject @ Target()

    def testModuleStateOwnsNumberTypes(self):
        # The module state releases each type it holds when the module is
        # cleared, so it must own a reference: one reference more than the
        # garbage collector can see, as _JObject has.
        import gc

        def unseen(tp):
            gc.collect()
            referrers = gc.get_referrers(tp)
            count = sys.getrefcount(tp) - len(referrers)
            del referrers
            return count
        expected = unseen(_jpype._JObject)
        for name in ("_JNumberLong", "_JNumberFloat", "_JBoolean"):
            with self.subTest(name):
                self.assertEqual(unseen(getattr(_jpype, name)), expected)

    @common.unittest.skipIf(sysconfig.get_config_var("Py_GIL_DISABLED"),
                            "free-threaded builds count references to heap "
                            "types per thread, which sys.getrefcount can't see")
    def testRecycledIntegersReleaseTheirType(self):
        # JByte/JShort/JInt/JLong recycle their blocks through a pool of
        # 4096; each instance must own one reference to its type, recycled
        # or not, and give it back when freed.
        from jpype.types import JByte, JShort, JInt, JLong
        for tp in (JByte, JShort, JInt, JLong):
            with self.subTest(tp.__name__):
                before = sys.getrefcount(tp)
                values = [tp(i % 100) for i in range(10000)]
                self.assertEqual(sys.getrefcount(tp) - before, 10000)
                del values
                self.assertEqual(sys.getrefcount(tp), before)

    def testJBooleanBoolRaises(self):
        with self.assertRaisesRegex(ValueError, "no truth value"):
            JBoolean(_BadBool())

    def testArrayOfShapelessBufferObjectDtype(self):
        Integer = jpype.JClass("java.lang.Integer")
        arr = JArray.of(bytearray(b"\x01\x02\x03"), Integer)
        self.assertIsInstance(arr, JArray(Integer))
        self.assertEqual(list(arr), [1, 2, 3])
