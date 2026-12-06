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
import jpype
import _jpype
import subrun
import os
from pathlib import Path
import unittest
import common

# test dir jpype/test
root = Path(__file__).parent.parent
cp_p = (root / "classes").absolute()
test_jar_p = (root / "jar").absolute()
assert cp_p.exists()
assert test_jar_p.exists()
cp = str(cp_p)
test_jar = str(test_jar_p)


@subrun.TestCase(individual=True)
class StartJVMCase(unittest.TestCase):
    def setUp(self):
        self.jvmpath = jpype.getDefaultJVMPath()

    def testStartup(self):
        with self.assertRaises(OSError):
            jpype.startJVM(convertStrings=False)
            jpype.startJVM(convertStrings=False)

    def testInitializeFalseBeforeStart(self):
        with self.assertRaises(jpype.JVMNotRunning):
            jpype.JClass("java.lang.String", initialize=False)

    def testInitializeFalseInOnJVMStart(self):
        found = []

        @jpype.onJVMStart
        def lookup():
            found.append(jpype.JClass("java.lang.String", initialize=False))
        jpype.startJVM(convertStrings=False)
        self.assertEqual(found, [jpype.JClass("java.lang.String")])

    def testRestart(self):
        """restarts are forbidden."""
        with self.assertRaises(OSError):
            jpype.startJVM(convertStrings=False)
            jpype.shutdownJVM()
            jpype.startJVM(convertStrings=False)

    def testInvalidArgsFalse(self):
        with self.assertRaises(RuntimeError):
            jpype.startJVM(
                "-for_sure_InVaLiD",
                ignoreUnrecognized=False, convertStrings=False,
            )

    def testInvalidArgsTrue(self):
        jpype.startJVM(
            "-for_sure_InVaLiD",
            ignoreUnrecognized=True,
            convertStrings=False,
        )

    def testClasspathArgKeyword(self):
        jpype.startJVM(classpath=cp, convertStrings=False)
        assert jpype.JClass('jpype.array.TestArray') is not None

    def testClasspathArgList(self):
        jpype.startJVM(
            classpath=[cp],
            convertStrings=False,
        )
        assert jpype.JClass('jpype.array.TestArray') is not None

    def testClasspathArgListEmpty(self):
        jpype.startJVM(
            classpath=[cp, ''],
            convertStrings=False,
        )
        assert jpype.JClass('jpype.array.TestArray') is not None

    def _cwdWithClass(self):
        # A working directory holding a class the class path does not.
        import shutil
        import tempfile
        d = Path(tempfile.mkdtemp())
        (d / "jpype" / "array").mkdir(parents=True)
        shutil.copy(cp_p / "jpype" / "array" / "TestArray.class", d / "jpype" / "array")
        os.chdir(d)

    def _assertCwdNotOnClassPath(self):
        with self.assertRaises(Exception):
            jpype.JClass('jpype.array.TestArray')
        path = str(jpype.JClass('java.lang.System').getProperty('java.class.path'))
        self.assertNotIn('', path.split(os.pathsep), path)

    def testNoClasspathExcludesCwd(self):
        self._cwdWithClass()
        jpype.startJVM(classpath=[])
        self._assertCwdNotOnClassPath()

    def testEmptyClasspathElementExcludesCwd(self):
        self._cwdWithClass()
        jpype.startJVM(classpath=[f"{test_jar}/plus+path&has=special#chars/sample_package.jar", ''])
        self._assertCwdNotOnClassPath()
        assert dir(jpype.JPackage('org.jpype.sample_package')) == ['A']

    def testNonASCIIClasspathExcludesCwd(self):
        self._cwdWithClass()
        jpype.startJVM(classpath=f"{test_jar}/unicode_à😎/sample_package.jar")
        self._assertCwdNotOnClassPath()
        assert dir(jpype.JPackage('org.jpype.sample_package')) == ['A', 'B']

    def testClasspathArgDef(self):
        jpype.startJVM('-Djava.class.path=%s' % cp, convertStrings=False)
        assert jpype.JClass('jpype.array.TestArray') is not None

    def testClasspathArgPath(self):
        jpype.startJVM(classpath=Path(cp), convertStrings=False)
        assert jpype.JClass('jpype.array.TestArray') is not None

    def testClasspathArgPathList(self):
        jpype.startJVM(classpath=[Path(cp)], convertStrings=False)
        assert jpype.JClass('jpype.array.TestArray') is not None

    def testClasspathArgGlob(self):
        jpype.startJVM(classpath=os.path.join(cp, '..', 'jar', 'mrjar*'))
        assert jpype.JClass('org.jpype.mrjar.A') is not None

    def testClasspathTwice(self):
        with self.assertRaises(TypeError):
            jpype.startJVM('-Djava.class.path=%s' %
                            cp, classpath=cp, convertStrings=False)

    def testClasspathBadType(self):
        with self.assertRaises(TypeError):
            jpype.startJVM(classpath=1, convertStrings=False)

    def testJVMPathArg_Str(self):
        jpype.startJVM(self.jvmpath, classpath=cp, convertStrings=False)
        assert jpype.JClass('jpype.array.TestArray') is not None

    def testJVMPathArg_None(self):
        # It is allowed to pass None as a JVM path
        jpype.startJVM(
            None,  # type: ignore
            classpath=cp,
        )
        assert jpype.JClass('jpype.array.TestArray') is not None

    def testJVMPathArg_NoArgs(self):
        jpype.startJVM(
            classpath=cp,
        )
        assert jpype.JClass('jpype.array.TestArray') is not None

    def testJVMPathArg_Path(self):
        with self.assertRaises(TypeError):
            jpype.startJVM(
                # Pass a path as the first argument. This isn't supported (this is
                # reflected in the type definition), but the fact that it "works"
                # gives rise to this test.
                Path(self.jvmpath),  # type: ignore
                convertStrings=False,
            )

    def testJVMPathKeyword_str(self):
        jpype.startJVM(
            classpath=cp,
            jvmpath=self.jvmpath,
            convertStrings=False,
        )
        assert jpype.JClass('jpype.array.TestArray') is not None

    def testJVMPathKeyword_Path(self):
        jpype.startJVM(jvmpath=Path(self.jvmpath), classpath=cp, convertStrings=False)
        assert jpype.JClass('jpype.array.TestArray') is not None

    def testPathTwice(self):
        with self.assertRaises(TypeError):
            jpype.startJVM(self.jvmpath, jvmpath=self.jvmpath)

    def testBadKeyword(self):
        with self.assertRaises(TypeError):
            jpype.startJVM(invalid=True)  # type: ignore

    def testAddJVMOption(self):
        jpype.addJVMOption("-Djpype.test.option1=hello")
        jpype.addJVMOption("-Djpype.test.option2=world")
        assert jpype.getJVMOptions() == [
            "-Djpype.test.option1=hello",
            "-Djpype.test.option2=world",
        ]
        jpype.startJVM(classpath=cp, convertStrings=False)
        System = jpype.JClass("java.lang.System")
        assert System.getProperty("jpype.test.option1") == "hello"
        assert System.getProperty("jpype.test.option2") == "world"

    def testAddJVMOptionExplicitOverrides(self):
        # Accumulated options compose with explicit *jvmargs, and an
        # explicit arg wins over an accumulated one for the same property.
        jpype.addJVMOption("-Djpype.test.option=fromoption")
        jpype.startJVM(
            "-Djpype.test.option=fromexplicit",
            classpath=cp,
            convertStrings=False,
        )
        System = jpype.JClass("java.lang.System")
        assert System.getProperty("jpype.test.option") == "fromexplicit"

    def testAddJVMOptionClassPath(self):
        # A class path given through addJVMOption is the class path, not
        # replaced by the one JPype passes.
        jpype.addJVMOption("-Djava.class.path=" + cp)
        jpype.startJVM(convertStrings=False)
        assert jpype.JClass("jpype.common.Fixture") is not None

    def testAddJVMOptionClassPathWithClasspath(self):
        jpype.addJVMOption("-Djava.class.path=" + cp)
        with self.assertRaises(TypeError):
            jpype.startJVM(classpath=cp, convertStrings=False)

    def testAddJVMOptionAfterStart(self):
        jpype.startJVM(classpath=cp, convertStrings=False)
        with self.assertRaises(OSError):
            jpype.addJVMOption("-Xmx1g")

    def testNonASCIIPath(self):
        """Test that paths with non-ASCII characters are handled correctly.
        Regression test for https://github.com/jpype-project/jpype/issues/1194
        """
        jpype.startJVM(jvmpath=Path(self.jvmpath), classpath=f"{test_jar}/unicode_à😎/sample_package.jar")
        cl = jpype.JClass("java.lang.ClassLoader").getSystemClassLoader()
        self.assertEqual(type(cl), jpype.JClass("org.jpype.internal.DynamicClassLoader"))
        assert dir(jpype.JPackage('org.jpype.sample_package')) == ['A', 'B']


    def testPlusAndSpecialCharsPath(self):
        """Test that classpath directories containing "+", "&", "=", or "#"
        are handled correctly.
        Regression test for https://github.com/jpype-project/jpype/issues/1413
        """
        jpype.startJVM(jvmpath=Path(self.jvmpath),
                        classpath=f"{test_jar}/plus+path&has=special#chars/sample_package.jar")
        assert dir(jpype.JPackage('org.jpype.sample_package')) == ['A']

    def testOldStyleNonASCIIPath(self):
        """Test that paths with non-ASCII characters are handled correctly.
        Regression test for https://github.com/jpype-project/jpype/issues/1194
        """
        jpype.startJVM(f"-Djava.class.path={test_jar}/unicode_à😎/sample_package.jar", jvmpath=Path(self.jvmpath))
        cl = jpype.JClass("java.lang.ClassLoader").getSystemClassLoader()
        self.assertEqual(type(cl), jpype.JClass("org.jpype.internal.DynamicClassLoader"))
        assert dir(jpype.JPackage('org.jpype.sample_package')) == ['A', 'B']

    def testNonASCIIPathWithSystemClassLoader(self):
        with self.assertRaises(ValueError):
            jpype.startJVM(
                "-Djava.system.class.loader=jpype.startup.TestSystemClassLoader",
                jvmpath=Path(self.jvmpath),
                classpath=f"{test_jar}/unicode_à😎/sample_package.jar"
            )

    def testOldStyleNonASCIIPathWithSystemClassLoader(self):
        with self.assertRaises(ValueError):
            jpype.startJVM(
                self.jvmpath,
                "-Djava.system.class.loader=jpype.startup.TestSystemClassLoader",
                f"-Djava.class.path={test_jar}/unicode_à😎/sample_package.jar"
            )

    @common.requireAscii
    def testASCIIPathWithSystemClassLoader(self):
        jpype.startJVM(
            "-Djava.system.class.loader=jpype.startup.TestSystemClassLoader",
            jvmpath=Path(self.jvmpath),
            classpath=cp
        )
        classloader = jpype.JClass("java.lang.ClassLoader").getSystemClassLoader()
        test_classLoader = jpype.JClass("jpype.startup.TestSystemClassLoader")
        self.assertEqual(type(classloader), test_classLoader)
        assert dir(jpype.JPackage('jpype.startup')) == ['TestSystemClassLoader']

    def testUnsupportedClassVersionMessage(self):
        """If org.jpype.jar can't be loaded because it was compiled for a
        newer Java than the running JVM supports, startJVM must surface
        the underlying UnsupportedClassVersionError rather than the
        generic, uninformative "Can't find org.jpype.jar support
        library" message. Regression test for
        https://github.com/jpype-project/jpype/issues/1312

        The support jar is on the JVM's module path, so a class shadowed
        from the classpath cannot replace it.  Instead this builds a
        private copy of the whole jar with the system class loader's
        class file corrupted, and points startJVM at it through
        jpype._core._findSupport, so the real, shared org.jpype.jar is
        never touched (replacing a jar another process still has open
        fails on Windows).
        """
        import zipfile
        import tempfile
        import shutil

        support_lib = Path(jpype.__file__).resolve(
        ).parent.parent / "org.jpype.jar"
        entry = "org/jpype/internal/DynamicClassLoader.class"
        tmp_dir = tempfile.mkdtemp()
        original = jpype._core._findSupport
        try:
            shadow_jar = os.path.join(tmp_dir, "org.jpype.jar")
            with zipfile.ZipFile(support_lib, 'r') as zin, \
                    zipfile.ZipFile(shadow_jar, 'w') as zout:
                for item in zin.infolist():
                    data = zin.read(item.filename)
                    if item.filename == entry:
                        # Class file bytes 4-8 (big endian) hold the major
                        # version.  Set it far beyond anything a real JVM
                        # will ever support so loading it always fails with
                        # UnsupportedClassVersionError.
                        data = bytearray(data)
                        data[6] = 0xFF
                        data[7] = 0xFF
                        data = bytes(data)
                    zout.writestr(item, data)

            jpype._core._findSupport = lambda: (shadow_jar, None)
            with self.assertRaisesRegex(
                    RuntimeError, r"is older than required Java version \d+") as cm:
                jpype.startJVM(convertStrings=False)
            self.assertNotEqual(
                str(cm.exception), "Can't find org.jpype.jar support library")
            # The translated message is chained to the JVM's own report.
            self.assertIn("UnsupportedClassVersion", str(cm.exception.__cause__))
            # Class file major 0xFFFF; Java versions are major - 44.
            self.assertRegex(str(cm.exception), r"older than required Java version 65491$")
        finally:
            jpype._core._findSupport = original
            shutil.rmtree(tmp_dir, ignore_errors=True)

    def testUnsupportedClassVersionMainInterpreter(self):
        """The same message when the first class JPype loads from the
        support jar, org.jpype.MainInterpreter, is the one that fails."""
        import zipfile
        import tempfile
        import shutil

        support_lib = Path(jpype.__file__).resolve(
        ).parent.parent / "org.jpype.jar"
        entry = "org/jpype/MainInterpreter.class"
        tmp_dir = tempfile.mkdtemp()
        original = jpype._core._findSupport
        try:
            shadow_jar = os.path.join(tmp_dir, "org.jpype.jar")
            with zipfile.ZipFile(support_lib, 'r') as zin, \
                    zipfile.ZipFile(shadow_jar, 'w') as zout:
                for item in zin.infolist():
                    data = zin.read(item.filename)
                    if item.filename == entry:
                        data = bytearray(data)
                        data[6] = 0xFF
                        data[7] = 0xFF
                        data = bytes(data)
                    zout.writestr(item, data)

            jpype._core._findSupport = lambda: (shadow_jar, None)
            with self.assertRaisesRegex(
                    RuntimeError, r"is older than required Java version \d+") as cm:
                jpype.startJVM(convertStrings=False)
            self.assertIn("UnsupportedClassVersion", str(cm.exception.__cause__))
        finally:
            jpype._core._findSupport = original
            shutil.rmtree(tmp_dir, ignore_errors=True)

    @common.requireAscii
    def testOldStyleASCIIPathWithSystemClassLoader(self):
        jpype.startJVM(
            self.jvmpath,
            "-Djava.system.class.loader=jpype.startup.TestSystemClassLoader",
            f"-Djava.class.path={cp}"
        )
        classloader = jpype.JClass("java.lang.ClassLoader").getSystemClassLoader()
        test_classLoader = jpype.JClass("jpype.startup.TestSystemClassLoader")
        self.assertEqual(type(classloader), test_classLoader)
        assert dir(jpype.JPackage('jpype.startup')) == ['TestSystemClassLoader']

    @common.requireAscii
    def testDefaultSystemClassLoader(self):
        # we introduce no behavior change unless absolutely necessary
        jpype.startJVM(jvmpath=Path(self.jvmpath))
        cl = jpype.JClass("java.lang.ClassLoader").getSystemClassLoader()
        self.assertNotEqual(type(cl), jpype.JClass("org.jpype.internal.DynamicClassLoader"))

    def testServiceWithNonASCIIPath(self):
        jpype.startJVM(
            self.jvmpath,
            "-Djava.locale.providers=SPI,CLDR",
            classpath=f"{test_jar}/unicode_à😎/service.jar",
        )
        ZoneId = jpype.JClass("java.time.ZoneId")
        ZoneRulesException = jpype.JClass("java.time.zone.ZoneRulesException")
        try:
            ZoneId.of("JpypeTest/Timezone")
        except ZoneRulesException:
            self.fail("JpypeZoneRulesProvider not loaded")

    def testShutdown(self):
        jpype.startJVM(self.jvmpath, classpath=cp)
        # Install a coverage hook
        jpype.JClass("jpype.common.OnShutdown").addCoverageHook(_jpype.JPypeContext)

        # Shutdown
        jpype.shutdownJVM()

        # Check that shutdown does not raise
        jpype._core._JTerminate()

    def testNativeAccessEnabledByDefault(self):
        # #1310: on JDK 21+, native access should be enabled by default so
        # that JPype's System.load() doesn't print a restricted-method
        # warning, without the caller having to pass the flag themselves.
        jpype.startJVM(self.jvmpath, classpath=cp)
        if jpype.getJVMVersion()[0] >= 21:
            module = jpype.JClass("org.jpype.internal.NativeContext").class_.getModule()
            self.assertTrue(module.isNativeAccessEnabled())
            # The classpath gets it too, as without the module.
            mx = jpype.JClass("java.lang.management.ManagementFactory").getRuntimeMXBean()
            passed = [str(a) for a in mx.getInputArguments()
                      if str(a).startswith("--enable-native-access")]
            self.assertEqual(len(passed), 1, passed)
            self.assertIn("ALL-UNNAMED", passed[0].partition("=")[2].split(","))

    def testNativeAccessUserOverrideNotDuplicated(self):
        # A caller-supplied --enable-native-access option should not be
        # dropped or duplicated by the default we add.
        jpype.startJVM(self.jvmpath, "--enable-native-access=ALL-UNNAMED",
                        classpath=cp)
        if jpype.getJVMVersion()[0] >= 21:
            module = jpype.JClass("org.jpype.internal.NativeContext").class_.getModule()
            self.assertTrue(module.isNativeAccessEnabled())
        # The option reaches the JVM once on every JDK (#1647).  Before 21
        # JPype can't tell the version, so it also asks the JVM to ignore
        # unrecognized options: JDK 17 to 20 apply it, and an older JDK starts
        # anyway (it still lists the option, but doesn't act on it).
        mx = jpype.JClass("java.lang.management.ManagementFactory").getRuntimeMXBean()
        passed = [str(a) for a in mx.getInputArguments()
                  if str(a).startswith("--enable-native-access")]
        # One option: the caller's modules, and org.jpype, which loads
        # JPype's native library as a named module.
        self.assertEqual(len(passed), 1, passed)
        self.assertIn("ALL-UNNAMED", passed[0].partition("=")[2].split(","))
