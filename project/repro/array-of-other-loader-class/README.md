# JArray cannot use a class of another class loader

Wrong: for a class known only to a `URLClassLoader`, `JArray(C)` and `C[2]` raise `TypeError: Class [LHidden; is not found`.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: they work as for a class of the class path.

Seen: `TypeError: Class [LHidden; is not found` for both. 3 of 3 runs on master.

Control: the same on a class of the class path, and `java.lang.reflect.Array.newInstance` for both.

Cause (from reading the code): `JPClass::newArrayType` builds the name `[LHidden;` and looks it up by name, with the class loader of JPype.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
