# A class from a jar added after the start has no code source

Wrong: `getProtectionDomain().getCodeSource()` of a class from a jar added with `addClassPath` is null.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the jar, as for a jar given at start.

Seen: no location. 3 of 3 runs on master.

Control: the same jar given at start.

Cause (from reading the code): `JPypeClassLoader.findClass` calls `defineClass` without a `ProtectionDomain`.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
