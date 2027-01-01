# destroy_jvm = False crashes at exit on free-threaded Python

Run: `python3.14t repro.py` with `JAVA_HOME` set; about 30 s.

Wrong: with `jpype.config.destroy_jvm = False`, a program that only starts the JVM and calls `shutdownJVM()` ends with a JVM report of SIGSEGV on the thread `Python Reference Queue`. The exit status is 0 or 1.
Expected: a clean end.
Cause: the JVM keeps running, so the reference thread still calls `JPypeReferenceNative.wake()` while Python finalizes. `wake()` (`jp_reference_queue.cpp`) runs `PyGC_Collect()` without the `Py_IsFinalizing()` test that `removeHostReference()` has. With that test added, 0 of 100 runs crash.
Control: the same program with `destroy_jvm = True`.
Versions: JPype master (`cbcc5e94`), CPython 3.14.10 free-threaded, JDK 25, Linux x86-64. 35 of 40 with the GIL on, 2 of 40 with it off. Not seen on CPython 3.12 (0 of 60). A second count gave 14 of 20 and 1 of 20.
