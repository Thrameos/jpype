# Class lookup can deadlock with a class loader that takes a lock

Wrong: JPype looks up a class while it holds the lock of its `TypeManager`, and the lookup runs the class loader. A thread that holds the loader's lock and calls into Python needs the same `TypeManager` lock. Both wait for ever.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: both threads finish.

Seen: a hang; the JVM reports `Found one Java-level deadlock`. 3 of 3 runs on master.

Control: the same with a listener written in Java.

Cause (from reading the code): `TypeManager.findClass` is `synchronized` and calls `Class.getMethods()`, which can run the class loader.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
