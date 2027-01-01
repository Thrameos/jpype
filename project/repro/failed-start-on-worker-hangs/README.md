# A process whose startJVM() failed on a worker thread does not exit

**Wrong**: when `startJVM()` runs on a thread other than the main thread and fails after the JVM was created, the script goes on to its end and then the process never exits.

**Run**: `python repro.py` with `JAVA_HOME` set.

**Expected**: the process ends, as after the same failure on the main thread.

**Seen**: 3 of 3 runs on master. Stopped after 40 s. The failure used here is an `org.jpype.jar` without its classes, as in JPype's tests of a failed start.

**Control**: the same failed start on the main thread ends; a good start on a worker ends.

**Cause**: on JDK 21+ `DestroyJavaVM` waits for the thread that created the JVM. The cure of #1756, attaching the worker again as a daemon, is in `initializeResources` in `jpype/_core.py`, which a failed native start never reaches (read in the code).

**Versions**: JPype 1.8.2.dev0, CPython 3.12, JDK 25, Linux x86-64. 1.7.1 also hangs, but on JDK 25 it hangs after any start on a worker thread, so the control can not pass there.
