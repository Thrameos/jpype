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
"""Java contracts kept by the views of Python objects that Java sees."""
import collections
import datetime
import io
import struct
import sys
import types

import _jpype
import jpype
from jpype import JClass, JObject
import common


class MappingViewTestCase(common.JPypeTestCase):

    def setUp(self):
        super().setUp()
        self.PyMapping = JClass("python.lang.PyMapping")
        self.PyDict = JClass("python.lang.PyDict")

    def testValuesRemoveTakesOneEntry(self):
        m = collections.UserDict({'a': 1, 'b': 1})
        jm = self.PyMapping @ m
        self.assertTrue(jm.values().remove(jm.get('a')))
        self.assertEqual(len(m), 1)

    def testValuesRemoveAllComparesByEquality(self):
        # Unhashable values are still compared.
        m = collections.UserDict({'a': [1], 'b': 2})
        jm = self.PyMapping @ m
        jm.values().removeAll(JClass('java.util.List').of(jm.get('b')))
        self.assertEqual(dict(m), {'a': [1]})

    def testKeySetRemoveKeyWithNoneValue(self):
        m = collections.UserDict({'a': None})
        jm = self.PyMapping @ m
        self.assertTrue(jm.keySet().remove('a'))
        self.assertEqual(dict(m), {})
        self.assertFalse(jm.keySet().remove('a'))

    def testEntrySetAddReportsChange(self):
        m = collections.UserDict({'a': 1})
        jm = self.PyMapping @ m
        entries = jm.entrySet()
        self.assertFalse(entries.addAll(JClass('java.util.List').copyOf(entries)))
        SimpleEntry = JClass('java.util.AbstractMap$SimpleEntry')
        key = jm.keySet().iterator().next()
        self.assertTrue(entries.add(SimpleEntry(key, JObject(2))))
        self.assertEqual(dict(m), {'a': 2})

    def testEntrySetValueReturnsOldValue(self):
        d = {'a': 1}
        entry = (self.PyDict @ d).entrySet().iterator().next()
        old = entry.setValue(JClass('python.lang.PyObject') @ 2)
        self.assertEqual(int(old), 1)
        self.assertEqual(d, {'a': 2})
        self.assertEqual(int(entry.getValue()), 2)


class SequenceViewTestCase(common.JPypeTestCase):

    def testTupleSetIsUnsupported(self):
        t = JClass("python.lang.PyTuple") @ (1, 2, 3)
        with self.assertRaises(JClass("java.lang.UnsupportedOperationException")):
            t.set(0, t.get(1))

    def testReadOnlyMemoryViewSetIsUnsupported(self):
        mv = JClass('python.lang.PyMemoryView') @ memoryview(b'abc')
        with self.assertRaises(JClass("java.lang.UnsupportedOperationException")):
            mv.set(0, mv.get(1))

    def testMemoryViewIndexOf(self):
        mv = JClass('python.lang.PyMemoryView') @ memoryview(b'abc')
        self.assertEqual(mv.indexOf(mv.get(1)), 1)

    def testListRemoveIf(self):
        items = [1, 2, 3]
        jl = JClass("python.lang.PyList") @ items
        Predicate = JClass('java.util.function.Predicate')
        self.assertTrue(jl.removeIf(Predicate @ (lambda o: int(o) != 2)))
        self.assertEqual(items, [2])

    def testTypeMro(self):
        self.assertEqual(list(JObject(dict, JClass('python.lang.PyType')).mro()),
                         [dict, object])


class CallableViewTestCase(common.JPypeTestCase):

    def testCallWithKeywords(self):
        f = JClass('python.lang.PyCallable') @ (lambda *a, **k: (len(a), sorted(k)))
        kw = JClass('python.lang.PyKwArgs').of().kw('x', 2)
        n, names = f.call(1, kw)
        self.assertEqual(int(n), 1)
        self.assertEqual([str(i) for i in names], ['x'])


class StreamViewTestCase(common.JPypeTestCase):

    def testInputStreamReadsOnlyWhatJavaAsks(self):
        # A Python stream passed to Java stays the caller's: Java must not
        # read ahead of what it uses.
        bio = io.BytesIO(struct.pack('>i', 42) + b'rest')
        self.assertEqual(JClass('java.io.DataInputStream')(bio).readInt(), 42)
        self.assertEqual(bio.read(), b'rest')

    def testOutputStreamWritesThrough(self):
        bio = io.BytesIO()
        out = JClass('java.io.DataOutputStream')(bio)
        out.writeByte(7)
        self.assertEqual(bio.getvalue(), b'\x07')

    def testReaderReadAfterClose(self):
        r = (JClass('python.io.PyStringIO') @ io.StringIO("hello")).asReader()
        r.read()
        r.close()
        r.close()
        with self.assertRaises(JClass('java.io.IOException')):
            r.read()

    def testWriterCloseTwice(self):
        f = JClass('java.io.ByteArrayOutputStream')().toPython()
        f.write(b'hi')
        f.close()
        f.close()
        f.flush()
        self.assertTrue(f.closed)

    def testReadlineZero(self):
        r = JClass('java.io.StringReader')('abc').toPython()
        self.assertEqual(r.readline(0), '')
        self.assertEqual(r.read(), 'abc')


class DateTimeViewTestCase(common.JPypeTestCase):

    def testAwareNeedsOffset(self):
        class NoOffset(datetime.tzinfo):
            def utcoffset(self, dt):
                return None
        d = JClass('python.datetime.PyDateTime') @ datetime.datetime(2020, 1, 1, tzinfo=NoOffset())
        self.assertFalse(d.isAware())


class LazyRegistrationTestCase(common.JPypeTestCase):

    def _module(self, name, cls_name):
        mod = types.ModuleType(name)
        cls = type(cls_name, (), {"__module__": name})
        setattr(mod, cls_name, cls)
        sys.modules[name] = mod
        self.addCleanup(sys.modules.pop, name, None)
        return mod, cls

    def _pending(self, module, cls_name, iface):
        # Registering replaces the interface's method table, which other
        # tests use: put it back afterwards.
        saved = [(d, dict(d)) for d in (_jpype._methods, _jpype._concrete,
                                         _jpype._cache_methods)]

        def restore():
            _jpype._lazy_pending.get(module, {}).pop(cls_name, None)
            for d, old in saved:
                d.clear()
                d.update(old)
        self.addCleanup(restore)
        _jpype._lazy_pending.setdefault(module, {})[cls_name] = (iface, "METHODS = {}")

    def testRegisteredUnderParentPackage(self):
        # A class can live in a submodule of the package it is registered
        # under (on Python 3.13 pathlib.Path is in pathlib._local).
        pkg, _ = self._module("_jpt_lazypkg", "Unused")
        impl, Thing = self._module("_jpt_lazypkg._impl", "Thing")
        pkg.Thing = Thing
        self._pending("_jpt_lazypkg", "Thing", "python.lang.PyObject")
        JClass('python.lang.PyObject') @ Thing()
        self.assertNotIn("Thing", _jpype._lazy_pending.get("_jpt_lazypkg", {}))
        self.assertIn(Thing, _jpype._concrete)

    def testFailedRegistrationIsReported(self):
        _, Bad = self._module("_jpt_lazybad", "Bad")
        self._pending("_jpt_lazybad", "Bad", "no.such.Interface")
        PyObject = JClass('python.lang.PyObject')
        with self.assertRaisesRegex(TypeError, "no.such.Interface"):
            PyObject @ Bad()
        # Reported once; the class is then an ordinary object.
        PyObject @ Bad()


class PickleLateClassTestCase(common.JPypeTestCase):

    def testUnpickleClassAddedAfterStart(self):
        import pathlib
        import tempfile
        from jpype.pickle import JPickler, JUnpickler
        compiler = common.systemJavaCompiler(self)
        with tempfile.TemporaryDirectory() as d:
            src = pathlib.Path(d) / "latepickle" / "Item.java"
            src.parent.mkdir()
            src.write_text("package latepickle;\n"
                           "public class Item implements java.io.Serializable {\n"
                           "  public int x = 5;\n"
                           "}\n")
            out = pathlib.Path(d) / "classes"
            out.mkdir()
            rc = compiler.run(None, None, None, jpype.JArray(jpype.JString)(
                [str(src), "-d", str(out)]))
            self.assertEqual(rc, 0)
            jpype.addClassPath(out.absolute())
            Item = JClass("latepickle.Item")
            buf = io.BytesIO()
            JPickler(buf).dump(Item())
            buf.seek(0)
            self.assertEqual(JUnpickler(buf).load().x, 5)


class PyJavaObjectRoundTripTestCase(common.JPypeTestCase):

    def testJavaObjectInPythonList(self):
        # A Java object stored in a Python list through the bridge is the
        # object itself, so Java finds it again.
        lst = []
        jl = JClass('python.lang.PyList') @ lst
        j = JClass('java.lang.Object')()
        jl.addAny(j)
        self.assertTrue(lst[0].equals(j))
        e = jl.get(0)
        self.assertTrue(jl.contains(e))
        self.assertEqual(jl.indexOf(e), 0)


class SetViewTestCase(common.JPypeTestCase):

    def testRemoveIf(self):
        s = {1, 2, 3}
        js = JClass('python.lang.PySet') @ s
        Pred = JClass('java.util.function.Predicate')
        self.assertTrue(js.removeIf(Pred @ (lambda o: int(o) != 2)))
        self.assertEqual(s, {2})

    def testIteratorRemove(self):
        s = {1, 2}
        it = (JClass('python.lang.PySet') @ s).iterator()
        it.next()
        it.remove()
        self.assertEqual(len(s), 1)
        with self.assertRaises(JClass('java.lang.IllegalStateException')):
            it.remove()


class StringViewTestCase(common.JPypeTestCase):

    def testIndexOfSubstringMissing(self):
        # index raises, as Python's str.index; find returns -1.
        s = JClass('python.lang.PyString') @ "hello world"
        self.assertEqual(s.indexOfSubstring("world"), 6)
        self.assertEqual(s.findSubstring("xyz"), -1)
        with self.assertRaises(ValueError):
            s.indexOfSubstring("xyz")


class ProbeTestCase(common.JPypeTestCase):

    def testPlainClassIsNotBuffer(self):
        PyBuffer = JClass('python.lang.PyBuffer')

        class Foo:
            pass
        self.assertNotIn(PyBuffer, _jpype.probe(Foo())[0])
        self.assertNotIn(PyBuffer, _jpype.probe(collections.UserList([1]))[0])
        self.assertIn(PyBuffer, _jpype.probe(bytearray(1))[0])


class PyJavaObjectCastTestCase(common.JPypeTestCase):

    def testCastNone(self):
        # A typed null, as a cast of None to any class gives.
        PJO = JClass('python.lang.PyJavaObject')
        n = JObject(None, PJO)
        self.assertIsInstance(n, PJO)
        self.assertEqual(n, None)
