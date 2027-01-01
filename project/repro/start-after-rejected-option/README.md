# After startJVM() with a rejected JVM option, a correct start fails

**Wrong**: `startJVM('-XX:+NoSuchOption')` raises and `isJVMStarted()` is False, so a program may try again. The next, correct, `startJVM()` fails with `Can't find org.jpype.jar support library`, and leaves `isJVMStarted()` True (that part is #1893).

**Run**: `python repro.py` with `JAVA_HOME` set.

**Expected**: the second start works, or raises an error that says a second try is not possible.

**Seen**: 3 of 3 runs. The same with `-Xmx10q`.

**Control**: the same start as the first one of a process works.

**Cause**: the JDK. After a failed `JNI_CreateJavaVM`, a second call returns success but `java.class.path` is empty, whatever was passed (seen with `ctypes`, without JPype, on JDK 11, 17, 21 and 25). JPype gives its jar to the JVM only through that property.

**Versions**: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
