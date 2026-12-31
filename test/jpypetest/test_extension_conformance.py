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
"""Backend conformance tests for Java classes defined from Python.

These drive the backend-neutral declaration model (org.jpype.extension)
directly: a ClassDecl is filled in from Python, Factory validates it against
the Java language and module rules, and the active ClassEmitter defines it.
Hook bodies are supplied through the DelegateProvider seam; here that is a
plain JPype proxy over a dict of Python functions, so nothing below depends
on how a particular delegate is implemented.

Each test states whether JPype allows or refuses the case, and with what
error.
"""
import gc
import unittest

import jpype
from jpype import JClass, JImplements, JOverride, JProxy
import common


def _unsupported():
    if not jpype.isJVMStarted():
        return None
    return JClass("org.jpype.extension.Factory").unsupportedReason()


PUBLIC, PRIVATE, PROTECTED, STATIC, FINAL = 1, 2, 4, 8, 16


class Builder:
    """Minimal stand-in for the Python front end: collect declarations and
    hook bodies, then define the class."""

    def __init__(self, name, *bases, module="conformance"):
        Class = JClass("java.lang.Class")
        ClassDecl = JClass("org.jpype.extension.ClassDecl")
        self.decl = ClassDecl(module, name, Class[:]([b.class_ for b in bases]))
        self.impl = {}

    @staticmethod
    def _types(types):
        Class = JClass("java.lang.Class")
        return Class[:]([t.class_ if hasattr(t, "class_") else t for t in types])

    @staticmethod
    def _type(t):
        if t is None:
            return None
        return t.class_ if hasattr(t, "class_") else t

    def ctor(self, params, body, modifiers=PUBLIC, throws=()):
        m = self.decl.addConstructor(self._types(params), None, self._types(throws), modifiers)
        self.impl[str(m.hookName())] = body
        return m

    def method(self, name, ret, params, body, modifiers=PUBLIC, override=False, throws=()):
        m = self.decl.addMethod(name, self._type(ret), self._types(params), None,
                                self._types(throws), modifiers, override)
        self.impl[str(m.hookName())] = body
        return m

    def define(self):
        impl = dict(self.impl)

        @JImplements("org.jpype.extension.DelegateProvider")
        class Provider:
            @JOverride
            def newInstanceHandle(self, cls):
                hooks = JClass(cls.getClassLoader().loadClass(cls.getName() + "$Hooks"))
                return JProxy(hooks, dict=impl)

            @JOverride
            def newClassHandle(self, cls):
                return self.newInstanceHandle(cls)

        cls = JClass("org.jpype.extension.Factory").define(self.decl, Provider())
        return JClass(cls)

    def refused(self, test, fragment):
        """Assert definition is refused with an IllegalArgumentException whose
        message contains fragment."""
        IAE = JClass("java.lang.IllegalArgumentException")
        with test.assertRaises(IAE) as cm:
            self.define()
        test.assertIn(fragment, str(cm.exception.getMessage()))


@unittest.skipIf(common.isAndroid(), "extensions are refused on Android")
class ExtensionConformanceTestCase(common.JPypeTestCase):

    def setUp(self):
        common.JPypeTestCase.setUp(self)
        reason = _unsupported()
        if reason is not None:
            raise unittest.SkipTest(str(reason))
        self.Base = JClass("jpype.extension.Base")
        self.Callers = JClass("jpype.extension.Callers")
        self.String = JClass("java.lang.String")
        self.Object = JClass("java.lang.Object")
        self.Int = JClass("java.lang.Integer").TYPE

    def concrete(self, name, extra=None, module="conformance"):
        """A Base subclass that implements the abstract compute(int)."""
        b = Builder(name, self.Base, module=module)
        b.ctor([], lambda self: None)
        b.method("compute", self.String, [self.Int],
                 lambda self, i: "py%d" % i, modifiers=PROTECTED, override=True)
        if extra:
            extra(b)
        return b

    # --- Which methods can be overridden ---------------------------------

    def testOverridePublicAllowed(self):
        """Allowed: public instance method; Java reaches it through a base
        reference."""
        b = self.concrete("PublicOverride", lambda b: b.method(
            "identity", self.Int, [self.Int], lambda self, i: i + 100, override=True))
        o = b.define()()
        self.assertEqual(self.Callers.identityInt(o, 1), 101)

    def testOverrideProtectedAbstractAllowed(self):
        """Allowed: protected abstract method, implemented as protected."""
        o = self.concrete("ProtectedAbstract").define()()
        self.assertEqual(o.callCompute(5), "py5")

    def testOverrideProtectedWidenedToPublicAllowed(self):
        """Allowed: widening protected to public, as in Java."""
        b = Builder("Widened", self.Base)
        b.ctor([], lambda self: None)
        b.method("compute", self.String, [self.Int], lambda self, i: "w", override=True)
        self.assertEqual(b.define()().callCompute(1), "w")

    def testMissingAbstractRefused(self):
        """Refused: an abstract method left unimplemented."""
        b = Builder("MissingAbstract", self.Base)
        b.ctor([], lambda self: None)
        b.refused(self, "must be implemented")

    def testOverrideAbstractInterfaceMethodAllowed(self):
        """Allowed: abstract interface method; the default method that calls
        it dispatches to Python."""
        Greeter = JClass("jpype.extension.Greeter")
        b = Builder("GreeterImpl", self.Object, Greeter)
        b.ctor([], lambda self: None)
        b.method("greet", self.String, [self.String], lambda self, w: "py " + str(w), override=True)
        o = b.define()()
        self.assertEqual(self.Callers.hello(o), "py hello")

    def testOverrideDefaultMethodAllowed(self):
        """Allowed: overriding an interface default method."""
        Greeter = JClass("jpype.extension.Greeter")
        b = Builder("GreeterDefault", self.Object, Greeter)
        b.ctor([], lambda self: None)
        b.method("greet", self.String, [self.String], lambda self, w: "x", override=True)
        b.method("hello", self.String, [], lambda self: "overridden", override=True)
        self.assertEqual(self.Callers.hello(b.define()()), "overridden")

    def testOverrideFinalMethodRefused(self):
        """Refused: final method."""
        b = self.concrete("FinalMethod", lambda b: b.method(
            "fin", self.String, [], lambda self: "x", override=True))
        b.refused(self, "cannot override final method")

    def testExtendFinalClassRefused(self):
        """Refused: final class (java.lang.String)."""
        b = Builder("FinalClass", self.String)
        b.ctor([], lambda self: None)
        b.refused(self, "it is final")

    def testOverrideStaticRefused(self):
        """Refused: an instance method with the signature of a static one."""
        b = self.concrete("StaticOverride", lambda b: b.method(
            "stat", self.String, [], lambda self: "x"))
        b.refused(self, "static method")

    def testOverridePrivateRefused(self):
        """Refused: @JOverride on a private base method."""
        b = self.concrete("PrivateOverride", lambda b: b.method(
            "priv", self.String, [], lambda self: "x", override=True))
        b.refused(self, "cannot override private method")

    def testPrivateSameNameNotAnOverride(self):
        """Allowed without @JOverride: a method named like a private base
        method is a new method, as in Java; the base never calls it."""
        b = self.concrete("PrivateShadow", lambda b: b.method(
            "priv", self.String, [], lambda self: "mine"))
        b.define()()

    def testReducedVisibilityRefused(self):
        """Refused: overriding public describe() as protected."""
        b = self.concrete("Reduced", lambda b: b.method(
            "describe", self.String, [], lambda self: "x", modifiers=PROTECTED, override=True))
        b.refused(self, "cannot reduce the visibility")

    def testOverrideNothingRefused(self):
        """Refused: @JOverride that matches no method."""
        b = self.concrete("NoMatch", lambda b: b.method(
            "nothing", self.String, [], lambda self: "x", override=True))
        b.refused(self, "overrides no")

    # --- Dispatch from Java ----------------------------------------------

    def testDispatchFromOtherThread(self):
        """Allowed: a Java thread that did not create the object calls the
        override."""
        o = self.concrete("Threaded").define()()
        self.assertEqual(self.Callers.computeOnThread(o, 6), "py6")

    def testConstructorVirtualCallReachesPython(self):
        """Defined: the handle is stored before super(...), so a virtual call
        from the base constructor reaches Python, before the Python
        constructor hook runs."""
        order = []
        b = Builder("CtorVirtual", self.Base)
        b.ctor([], lambda self: order.append("init"))
        b.method("compute", self.String, [self.Int], lambda self, i: "", modifiers=PROTECTED, override=True)
        b.method("describe", self.String, [], lambda self: order.append("describe") or "python",
                 override=True)
        o = b.define()()
        self.assertEqual(order, ["describe", "init"])
        self.assertEqual(o.seenInConstructor, "python")

    # --- Overloads -------------------------------------------------------

    def testOverrideOneOverload(self):
        """Overriding identity(int) leaves identity(Object) with the base."""
        b = self.concrete("OneOverload", lambda b: b.method(
            "identity", self.Int, [self.Int], lambda self, i: -1, override=True))
        o = b.define()()
        self.assertEqual(self.Callers.identityInt(o, 5), -1)
        s = self.String("same")
        self.assertTrue(self.Callers.identityObject(o, s).equals(s))

    # --- Covariant returns, generics and bridges ---------------------------

    def testCovariantReturnBridge(self):
        """Allowed: Object make() overridden as String make(); a bridge with
        the base descriptor dispatches to Python."""
        b = self.concrete("Covariant", lambda b: b.method(
            "make", self.String, [], lambda self: "made", override=True))
        cls = b.define()
        o = cls()
        self.assertEqual(str(self.Callers.make(o)), "made")
        bridges = [m for m in cls.class_.getDeclaredMethods() if m.isBridge()]
        self.assertEqual(len(bridges), 1)

    def testGenericBridge(self):
        """Allowed: GenericBase<T>.apply(T) overridden as apply(String) with
        @JOverride; Java calls through the erased apply(Object)."""
        GenericBase = JClass("jpype.extension.GenericBase")
        b = Builder("Generic", GenericBase)
        b.ctor([], lambda self: None)
        b.method("apply", self.String, [self.String], lambda self, v: "applied " + str(v), override=True)
        o = b.define()()
        self.assertEqual(str(GenericBase.callApply(o, "x")), "applied x")

    def testGenericBridgeWrongArgument(self):
        """Defined: the bridge's checkcast rejects a wrong argument type with
        ClassCastException before Python is reached."""
        GenericBase = JClass("jpype.extension.GenericBase")
        reached = []
        b = Builder("GenericCast", GenericBase)
        b.ctor([], lambda self: None)
        b.method("apply", self.String, [self.String], lambda self, v: reached.append(v), override=True)
        o = b.define()()
        with self.assertRaises(JClass("java.lang.ClassCastException")):
            GenericBase.callApply(o, JClass("java.lang.Integer")(1))
        self.assertEqual(reached, [])

    def testGenericWithoutOverrideRefused(self):
        """Refused: without @JOverride no bridge is made, so the erased
        abstract apply(Object) is unimplemented."""
        GenericBase = JClass("jpype.extension.GenericBase")
        b = Builder("GenericNoOverride", GenericBase)
        b.ctor([], lambda self: None)
        b.method("apply", self.String, [self.String], lambda self, v: v)
        b.refused(self, "must be implemented")

    # --- Super and protected members ---------------------------------------

    def _accessor(self, cls, name, *types):
        m = cls.class_.getDeclaredMethod(name, *types)
        # Test-only: the accessor is a private member of the generated class
        # (in the open, unnamed module of its own loader).  The base's
        # protected member itself is never opened.
        m.setAccessible(True)
        return m

    def testProtectedFieldAccessor(self):
        """Allowed: an inherited protected field is reached by a generated
        private getter/setter (getfield/putfield from the subclass)."""
        cls = self.concrete("ProtectedField").define()
        o = cls()
        get = self._accessor(cls, "jpype$get$protectedField")
        put = self._accessor(cls, "jpype$set$protectedField", self.Int)
        self.assertEqual(get.invoke(o), 7)
        put.invoke(o, JClass("java.lang.Integer")(9))
        self.assertEqual(get.invoke(o), 9)

    def testProtectedSuperAccessor(self):
        """Allowed: an inherited protected method is reached by a generated
        invokespecial accessor."""
        cls = self.concrete("ProtectedSuper").define()
        o = cls()
        helper = self._accessor(cls, "jpype$super$protectedHelper")
        self.assertEqual(str(helper.invoke(o)), "helper:3")

    def testNoAccessorForPrivateOrPackageMembers(self):
        """Refused by construction: no accessor for private or
        package-private members of the base."""
        cls = self.concrete("NoPrivateAccess").define()
        names = [str(m.getName()) for m in cls.class_.getDeclaredMethods()]
        self.assertNotIn("jpype$get$privateField", names)
        self.assertNotIn("jpype$super$priv", names)
        self.assertNotIn("jpype$super$pkg", names)

    def testSuperPublicFromJava(self):
        """Not overridden: identity(int) still runs the base body."""
        o = self.concrete("SuperPublic").define()()
        self.assertEqual(self.Callers.identityInt(o, 4), 4)

    # --- Constructors --------------------------------------------------------

    def testConstructorChainingMatchingSignature(self):
        """A constructor whose parameters match a base constructor chains to
        it, with the arguments forwarded."""
        seen = []
        b = Builder("ChainInt", self.Base)
        b.ctor([self.Int], lambda self, i: seen.append(i))
        b.method("compute", self.String, [self.Int], lambda self, i: "", modifiers=PROTECTED, override=True)
        o = b.define()(5)
        self.assertEqual(list(o.events), ["Base(int)"])
        self.assertEqual(seen, [5])

    def testConstructorFallsBackToNoArg(self):
        """Defined: with no matching base constructor, the accessible no-arg
        base constructor is used."""
        b = Builder("ChainString", self.Base)
        b.ctor([self.String], lambda self, s: None)
        b.method("compute", self.String, [self.Int], lambda self, i: "", modifiers=PROTECTED, override=True)
        o = b.define()("x")
        self.assertEqual(list(o.events), ["Base()"])

    def testConstructorOverloadsAndConversion(self):
        """Overloaded constructors; Python ints convert per signature."""
        seen = []
        b = Builder("CtorOverloads", self.Base)
        b.ctor([], lambda self: seen.append("()"))
        b.ctor([self.Int], lambda self, i: seen.append(("int", i)))
        b.method("compute", self.String, [self.Int], lambda self, i: "", modifiers=PROTECTED, override=True)
        cls = b.define()
        cls()
        cls(3)
        self.assertEqual(seen, ["()", ("int", 3)])

    def testConstructorNoAccessibleBaseRefused(self):
        """Refused: no matching or no-arg accessible base constructor."""
        b = Builder("NoBaseCtor", JClass("java.lang.Number"))
        b.ctor([self.String], lambda self, s: None)
        b.refused(self, "Abstract method")
        b2 = Builder("NoBaseCtor2", JClass("java.io.StringReader"))
        b2.ctor([self.Int], lambda self, i: None)
        b2.refused(self, "no matching public or protected constructor")

    def testConstructorRequired(self):
        """Refused: an extension must declare a Java constructor."""
        b = Builder("NoCtor", self.Object)
        b.refused(self, "at least one Java constructor")

    def testConstructorException(self):
        """A Java exception raised by the Python constructor hook propagates
        out of the Java constructor unchanged."""
        IOException = JClass("java.io.IOException")

        def boom(self):
            raise IOException("ctor failed")
        b = Builder("CtorThrows", self.Object)
        b.ctor([], boom, throws=[IOException])
        cls = b.define()
        with self.assertRaises(IOException):
            cls()
        ctor = cls.class_.getDeclaredConstructors()[0]
        self.assertEqual(list(ctor.getExceptionTypes()), [IOException])

    # --- Exceptions and return conversion ------------------------------------

    def testCheckedExceptionPassesThrough(self):
        """A Java checked exception raised in Python reaches the Java caller
        unwrapped (every hook declares Throwable)."""
        IOException = JClass("java.io.IOException")

        def compute(self, i):
            raise IOException("checked")
        b = Builder("Checked", self.Base)
        b.ctor([], lambda self: None)
        b.method("compute", self.String, [self.Int], compute, modifiers=PROTECTED, override=True)
        ex = self.Callers.callAndCatch(b.define()(), 1)
        self.assertIsInstance(ex, IOException)

    def testPythonExceptionReachesJava(self):
        """Defined by the current proxy delegate: a Python exception reaches
        Java as a RuntimeException.  A bridge delegate must define its own
        mapping."""
        def compute(self, i):
            raise ValueError("python")
        b = Builder("PyError", self.Base)
        b.ctor([], lambda self: None)
        b.method("compute", self.String, [self.Int], compute, modifiers=PROTECTED, override=True)
        ex = self.Callers.callAndCatch(b.define()(), 1)
        self.assertIsInstance(ex, JClass("java.lang.RuntimeException"))

    def testWrongReturnType(self):
        """Defined by the current proxy delegate: returning the wrong type
        fails in Java, before the method returns."""
        b = Builder("WrongReturn", self.Base)
        b.ctor([], lambda self: None)
        b.method("compute", self.String, [self.Int], lambda self, i: 5, modifiers=PROTECTED, override=True)
        ex = self.Callers.callAndCatch(b.define()(), 1)
        self.assertIsNotNone(ex)

    # --- Interfaces and standard methods --------------------------------------

    def testExtraInterface(self):
        """Allowed: an interface alongside the base class."""
        ran = []
        Runnable = JClass("java.lang.Runnable")
        b2 = Builder("WithRunnable", self.Base, Runnable)
        b2.ctor([], lambda self: None)
        b2.method("compute", self.String, [self.Int], lambda self, i: "", modifiers=PROTECTED, override=True)
        b2.method("run", None, [], lambda self: ran.append(1), override=True)
        o = b2.define()()
        self.Callers.run(o)
        self.assertEqual(ran, [1])
        self.assertTrue(Runnable.class_.isInstance(o))

    def testStandardMethods(self):
        """equals/hashCode/toString overrides are seen by Java collections and
        String.valueOf."""
        b = Builder("Std", self.Object)
        b.ctor([], lambda self: None)
        b.method("toString", self.String, [], lambda self: "I am python", override=True)
        b.method("hashCode", self.Int, [], lambda self: 42, override=True)
        b.method("equals", JClass("java.lang.Boolean").TYPE, [self.Object],
                 lambda self, other: True, override=True)
        cls = b.define()
        o1, o2 = cls(), cls()
        self.assertEqual(str(self.Callers.stringOf(o1)), "I am python")
        self.assertEqual(o1.hashCode(), 42)
        self.assertTrue(self.Callers.inSet(o1, o2))

    # --- Lookups by Java ---------------------------------------------------

    def testNamedClassLookups(self):
        """Named (not hidden) classes: getName is stable and readable,
        Class.forName through the class's own loader works, reflection sees
        the declared members, and stack frames show the class."""
        cls = self.concrete("Named", module="conformance.pkg").define()
        jc = cls.class_
        name = str(jc.getName())
        self.assertEqual(name, "jpype.ext.conformance.pkg.Named")
        self.assertFalse(jc.isHidden())
        Class = JClass("java.lang.Class")
        self.assertTrue(Class.forName(name, False, jc.getClassLoader()).equals(jc))
        # Not visible by name from the application loader.
        with self.assertRaises(JClass("java.lang.ClassNotFoundException")):
            Class.forName(name)
        self.assertIn("compute", [str(m.getName()) for m in jc.getDeclaredMethods()])
        # Stack traces include the generated frame.
        IOException = JClass("java.io.IOException")

        def compute(self, i):
            raise IOException("trace")
        b = Builder("Traced", self.Base, module="conformance.pkg")
        b.ctor([], lambda self: None)
        b.method("compute", self.String, [self.Int], compute, modifiers=PROTECTED, override=True)
        ex = self.Callers.callAndCatch(b.define()(), 1)
        frames = [str(f.getClassName()) for f in ex.getStackTrace()]
        self.assertIn("jpype.ext.conformance.pkg.Traced", frames)

    def testRedefinitionGetsFreshLoader(self):
        """Defining the same Python name twice gives two distinct classes,
        each in its own loader (no LinkageError)."""
        a = self.concrete("Twice").define()
        b = self.concrete("Twice").define()
        self.assertFalse(a.class_.equals(b.class_))
        self.assertEqual(str(a.class_.getName()), str(b.class_.getName()))

    # --- Module system ------------------------------------------------------

    def testExportedJdkBaseAllowed(self):
        """Allowed: public class in an exported package of java.base
        (java.util.AbstractList), with its protected field modCount reached
        through the generated accessor."""
        AbstractList = JClass("java.util.AbstractList")
        b = Builder("PyList", AbstractList)
        b.ctor([], lambda self: None)
        b.method("get", self.Object, [self.Int], lambda self, i: JClass("java.lang.Integer")(i * 10),
                 override=True)
        b.method("size", self.Int, [], lambda self: 3, override=True)
        cls = b.define()
        o = cls()
        copy = JClass("java.util.ArrayList")(o)
        self.assertEqual([int(i) for i in copy], [0, 10, 20])
        get = self._accessor(cls, "jpype$get$modCount")
        self.assertEqual(get.invoke(o), 0)

    def testProtectedOverrideAcrossModules(self):
        """Allowed: overriding a protected method of a java.base class from
        the unnamed module (AbstractList.removeRange)."""
        AbstractList = JClass("java.util.AbstractList")
        called = []
        b = Builder("PyRemoveRange", AbstractList)
        b.ctor([], lambda self: None)
        b.method("get", self.Object, [self.Int], lambda self, i: None, override=True)
        b.method("size", self.Int, [], lambda self: 0, override=True)
        b.method("removeRange", None, [self.Int, self.Int],
                 lambda self, a, z: called.append((a, z)), modifiers=PROTECTED, override=True)
        o = b.define()()
        o.subList(0, 0).clear()
        self.assertEqual(called, [(0, 0)])

    def testNonExportedPackageRefused(self):
        """Refused: public class in a package java.base does not export."""
        b = Builder("Internal", JClass("sun.nio.ch.SelectorProviderImpl"))
        b.ctor([], lambda self: None)
        b.refused(self, "is not exported by module java.base")

    def testSealedRefused(self):
        """Refused: sealed type (java.lang.constant.ConstantDesc, JDK 17+)."""
        b = Builder("Sealed", self.Object, JClass("java.lang.constant.ConstantDesc"))
        b.ctor([], lambda self: None)
        b.refused(self, "sealed")

    def testPackagePrivateAbstractRefused(self):
        """Refused: an abstract package-private method cannot be implemented
        from another package, so Java dispatch could never reach Python."""
        b = Builder("PkgAbstract", JClass("jpype.extension.PackageAbstract"))
        b.ctor([], lambda self: None)
        b.method("hidden", self.String, [], lambda self: "never")
        b.refused(self, "package-private and cannot be implemented from another package")

    def testPackagePrivateOverrideRefused(self):
        """Refused: @JOverride of a package-private concrete method."""
        b = self.concrete("PkgOverride", lambda b: b.method(
            "pkg", self.String, [], lambda self: "x", override=True))
        b.refused(self, "package-private")

    def testBaseFromOtherLoader(self):
        """Allowed: a base loaded by a separate URLClassLoader resolves
        through the extension loader's peer list."""
        import pathlib
        classes = pathlib.Path(common.__file__).resolve().parent.parent / "classes"
        URL = JClass("java.net.URL")
        URLClassLoader = JClass("java.net.URLClassLoader")
        ClassLoader = JClass("java.lang.ClassLoader")
        loader = URLClassLoader(URL[:]([URL(classes.as_uri() + "/")]), ClassLoader.getPlatformClassLoader())
        Other = JClass(loader.loadClass("jpype.extension.Base"))
        self.assertFalse(Other.class_.equals(self.Base.class_))
        b = Builder("OtherLoader", Other)
        b.ctor([], lambda self: None)
        b.method("compute", self.String, [self.Int], lambda self, i: "other", modifiers=PROTECTED,
                 override=True)
        o = b.define()()
        self.assertEqual(o.callCompute(1), "other")

    def testTwoBaseClassesRefused(self):
        """Refused: more than one base class."""
        b = Builder("TwoBases", self.Base, JClass("java.util.AbstractList"))
        b.ctor([], lambda self: None)
        b.refused(self, "Only one Java base class")

    # --- Lifetime ------------------------------------------------------------

    def testJavaOnlyHolder(self):
        """Allowed: an object only Java holds keeps working after every
        Python reference is gone (Java owns the handle)."""
        cls = self.concrete("JavaHeld").define()
        holder = JClass("java.util.ArrayList")()
        holder.add(cls())
        gc.collect()
        self.assertEqual(holder.get(0).callCompute(2), "py2")

    def testPythonOnlyHolderCollectable(self):
        """The Java object is collectable once Python drops it: the handle is
        owned by the Java object, not the other way round, so no cycle is
        created by this delegate."""
        cls = self.concrete("PyHeld").define()
        o = cls()
        ref = JClass("java.lang.ref.WeakReference")(o)
        del o
        System = JClass("java.lang.System")
        for _ in range(20):
            gc.collect()
            System.gc()
            if ref.get() is None:
                break
        self.assertIsNone(ref.get())


class ExtensionGateTestCase(common.JPypeTestCase):

    def testGateReason(self):
        """On JDK < 24, or Android, or a build without the backend, the
        reason names the requirement; otherwise there is none."""
        Factory = JClass("org.jpype.extension.Factory")
        reason = Factory.unsupportedReason()
        feature = int(str(JClass("java.lang.System").getProperty("java.specification.version")).split(".")[-1])
        if feature >= 24:
            self.assertIsNone(reason)
        else:
            self.assertIn("JDK 24", str(reason))
            ClassDecl = JClass("org.jpype.extension.ClassDecl")
            Class = JClass("java.lang.Class")
            decl = ClassDecl("m", "X", Class[:]([JClass("java.lang.Object").class_]))
            with self.assertRaises(JClass("java.lang.UnsupportedOperationException")):
                Factory.define(decl, None)
