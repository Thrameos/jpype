# *****************************************************************************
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
""" Misuse of the class and module API must raise, not crash the interpreter. """
import subprocess
import sys
import _jpype
from jpype.types import *
import common


class SubclassCheckTestCase(common.JPypeTestCase):

    def testNonTypeArgument(self):
        # A java.lang.Class instance is an object, not a Python type.
        with self.assertRaises(TypeError):
            issubclass(JClass("java.lang.String").class_, _jpype._JNumberLong)

    def testStillWorks(self):
        self.assertTrue(issubclass(JClass("java.lang.Integer"), JClass("java.lang.Number")))
        self.assertFalse(issubclass(JClass("java.lang.String"), JClass("java.lang.Number")))


class ModuleFunctionTestCase(common.JPypeTestCase):

    def testCollectArguments(self):
        with self.assertRaises(TypeError):
            _jpype._collect()
        with self.assertRaises(TypeError):
            _jpype._collect("x")


class GcStatsNotRunningTestCase(common.JPypeTestCase):
    """ gcStats() needs a running JVM; that is an exception, not an abort. """

    def testBeforeStart(self):
        code = ("import jpype, _jpype\n"
                "try:\n"
                "    _jpype.gcStats()\n"
                "except Exception as ex:\n"
                "    print(type(ex).__name__)\n")
        p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("JVMNotRunning", p.stdout)

    def testAfterShutdown(self):
        code = ("import jpype, _jpype\n"
                "jpype.startJVM()\n"
                "jpype.shutdownJVM()\n"
                "try:\n"
                "    _jpype.gcStats()\n"
                "except Exception as ex:\n"
                "    print(type(ex).__name__)\n")
        p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("JVMNotRunning", p.stdout)


class SubclassCheckAfterShutdownTestCase(common.unittest.TestCase):

    def testClassInstanceAfterShutdown(self):
        # A Class instance is resolved through the JVM, so after shutdown it
        # is not a class at all.
        code = ("import jpype\n"
                "from jpype.types import *\n"
                "jpype.startJVM()\n"
                "c = JClass('java.lang.String').class_\n"
                "jpype.shutdownJVM()\n"
                "try:\n"
                "    issubclass(c, JString)\n"
                "except TypeError as ex:\n"
                "    print('TypeError', ex)\n"
                "print(issubclass(JString, JObject))\n")
        p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("TypeError issubclass() arg 1 must be a class", p.stdout)
        self.assertIn("True", p.stdout)


class AttachNotRunningTestCase(common.JPypeTestCase):
    """ Attaching a thread needs a running JVM; that is an exception, not a crash. """

    def check(self, setup, attach):
        code = ("import warnings, jpype, _jpype\n"
                "warnings.simplefilter('ignore')\n"
                + setup +
                "try:\n"
                "    " + attach + "\n"
                "except jpype.JVMNotRunning:\n"
                "    print('JVMNotRunning')\n")
        p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("JVMNotRunning", p.stdout)

    def testBeforeStart(self):
        for attach in ("jpype.attachThreadToJVM()", "_jpype.attachThreadAsDaemon()"):
            with self.subTest(attach=attach):
                self.check("", attach)

    def testAfterShutdown(self):
        for attach in ("jpype.attachThreadToJVM()", "_jpype.attachThreadAsDaemon()"):
            with self.subTest(attach=attach):
                self.check("jpype.startJVM()\njpype.shutdownJVM()\n", attach)


class ContextNotRunningTestCase(AttachNotRunningTestCase):
    """ The module's context objects need a running JVM. """

    def testBeforeStart(self):
        for call in ("_jpype.context()", "_jpype.interpreter()"):
            with self.subTest(call=call):
                self.check("", call)

    def testAfterShutdown(self):
        for call in ("_jpype.context()", "_jpype.interpreter()"):
            with self.subTest(call=call):
                self.check("jpype.startJVM()\njpype.shutdownJVM()\n", call)


class UninitializedClassTestCase(common.unittest.TestCase):
    """ A class made by _JClass.__new__ without __init__ must not crash. """

    def testChecksAndDoc(self):
        code = ("import jpype, _jpype\n"
                "jpype.startJVM()\n"
                "X = _jpype._JClass.__new__(_jpype._JClass, 'X', (_jpype._JObject,), {})\n"
                "print(isinstance(1, X), issubclass(int, X))\n"
                "try:\n"
                "    X.__doc__\n"
                "except AttributeError:\n"
                "    print('AttributeError')\n")
        p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("False False", p.stdout)
        self.assertIn("AttributeError", p.stdout)


def _run(code, timeout=120):
    return subprocess.run([sys.executable, "-c", code], capture_output=True,
                          text=True, timeout=timeout)


class UseAfterShutdownTestCase(common.unittest.TestCase):
    """ Array and char operations after shutdownJVM() raise, not crash. """

    def check(self, setup, use):
        code = ("import jpype\n"
                "from jpype.types import *\n"
                "jpype.startJVM()\n"
                + setup +
                "jpype.shutdownJVM()\n"
                "try:\n"
                "    " + use + "\n"
                "    print('no error')\n"
                "except Exception as ex:\n"
                "    print(type(ex).__name__)\n")
        p = _run(code)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("JVMNotRunning", p.stdout)

    def testArrayInit(self):
        self.check("IntArr = JArray(JInt)\n", "IntArr([1, 2])")

    def testObjectArrayGetItem(self):
        self.check("a = JArray(JString)(['a', 'b'])\n", "a[0]")

    def testObjectArrayIterate(self):
        self.check("it = iter(JArray(JString)(['a', 'b']))\n", "next(it)")

    def testPullTo(self):
        self.check("import array\na = JArray(JInt)([1, 2, 3])\n",
                   "a.pullTo(array.array('i', [0, 0, 0]))")

    def testCharNew(self):
        self.check("", "JChar('a')")


class FieldDescriptorTestCase(common.unittest.TestCase):
    """ A field descriptor applies only to instances of its class. """

    def check(self, use):
        code = ("import jpype\n"
                "from jpype.types import *\n"
                "jpype.startJVM()\n"
                "fx = JClass('java.awt.Point').__dict__['x']\n"
                "s = JString('hello')\n"
                "try:\n"
                "    " + use + "\n"
                "    print('no error')\n"
                "except TypeError as ex:\n"
                "    print('TypeError')\n"
                "print(s)\n")
        p = _run(code)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("TypeError", p.stdout)
        self.assertIn("hello", p.stdout)

    def testGetOnPrimitive(self):
        self.check("fx.__get__(JInt(5))")

    def testGetOnOtherClass(self):
        self.check("fx.__get__(s)")

    def testSetOnOtherClass(self):
        self.check("fx.__set__(s, 0x41414141)")


class MethodCodeNearRecursionLimitTestCase(common.unittest.TestCase):

    def testCodeNearRecursionLimit(self):
        # Building __code__ can fail with RecursionError; that is raised,
        # not dereferenced.
        code = ("import sys, jpype\n"
                "from jpype.types import *\n"
                "jpype.startJVM()\n"
                "s = JString('x')\n"
                "def probe(d):\n"
                "    if d:\n"
                "        return probe(d - 1)\n"
                "    return s.length.__code__\n"
                "for d in range(sys.getrecursionlimit()):\n"
                "    try:\n"
                "        probe(d)\n"
                "    except RecursionError:\n"
                "        pass\n"
                "print('done')\n")
        p = _run(code)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("done", p.stdout)


class PrimitiveAsPyObjectTestCase(common.unittest.TestCase):

    def testPrimitiveIsBoxed(self):
        # A Java primitive passed where a PyObject is expected is boxed
        # first, as any Java object is wrapped.
        code = ("import jpype\n"
                "from jpype.types import *\n"
                "jpype.startJVM()\n"
                "r = JClass('python.lang.PyAttributes')(JInt(5))\n"
                "print('made', r is not None)\n")
        p = _run(code)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("made True", p.stdout)


class InstanceCheckErrorTestCase(common.unittest.TestCase):

    def testInstanceCheckRaises(self):
        # An error while checking isinstance against a Java interface or
        # exception class is a Python exception, not an abort.
        code = ("import jpype, _jpype\n"
                "from jpype.types import *\n"
                "jpype.startJVM()\n"
                "if not hasattr(_jpype, 'fault'):\n"
                "    print('skip')\n"
                "    raise SystemExit(0)\n"
                "s = JString('a')\n"
                "_jpype.fault('PyJPModule_getContext')\n"
                "try:\n"
                "    isinstance(s, jpype.JException)\n"
                "    print('no error')\n"
                "except Exception as ex:\n"
                "    print('raised', type(ex).__name__)\n"
                "_jpype.fault(None)\n")
        p = _run(code)
        self.assertEqual(p.returncode, 0, p.stderr)
        if "skip" in p.stdout:
            self.skipTest("instrumentation required")
        self.assertIn("raised", p.stdout)


class StartupErrorTestCase(common.unittest.TestCase):

    def testErrorDuringStartupRaises(self):
        # An error in a native call made while the JVM starts is raised by
        # startJVM, not a crash.
        code = ("import jpype, _jpype\n"
                "if not hasattr(_jpype, 'fault'):\n"
                "    print('skip')\n"
                "    raise SystemExit(0)\n"
                "_jpype.fault('JPJavaFrame::GetLongArrayElements')\n"
                "try:\n"
                "    jpype.startJVM()\n"
                "    print('started')\n"
                "except Exception as ex:\n"
                "    print('raised', type(ex).__name__)\n")
        p = _run(code)
        if "skip" in p.stdout:
            self.skipTest("instrumentation required")
        self.assertEqual(p.returncode, 0, p.stderr)


class ShutdownHookTestCase(common.unittest.TestCase):

    def testDuplicateHookRefused(self):
        # As Runtime.addShutdownHook: a thread is registered once, and the
        # registered one still runs at exit.
        code = ("import jpype\n"
                "from jpype import JImplements, JOverride\n"
                "jpype.startJVM()\n"
                "@JImplements('java.lang.Runnable')\n"
                "class R:\n"
                "    @JOverride\n"
                "    def run(self):\n"
                "        print('hook ran', flush=True)\n"
                "t = jpype.java.lang.Thread(R())\n"
                "rt = jpype.java.lang.Runtime.getRuntime()\n"
                "rt.addShutdownHook(t)\n"
                "try:\n"
                "    rt.addShutdownHook(t)\n"
                "except jpype.java.lang.IllegalArgumentException:\n"
                "    print('refused')\n")
        p = _run(code)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("refused", p.stdout)
        self.assertIn("hook ran", p.stdout)
