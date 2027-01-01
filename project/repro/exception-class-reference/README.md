# Each Java exception leaves one more reference to its class

After 1000 Java exceptions caught in Python, `sys.getrefcount` of the exception class has grown by
1000.  No memory grows, and the class lives as long as the JVM in any case, so a user sees only the
count.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: no growth.
Cause (read): `native/common/jp_exception.cpp` does `Py_INCREF(type)` before `PyErr_SetObject`,
which takes its own reference.
Control: a call that does not raise, and an exception raised from Python.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
