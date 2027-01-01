# On JDK 17 a program that started the JVM on a worker thread does not exit

**Wrong**: if `startJVM()` runs on a worker thread that then ends, and the main thread never uses Java, the process hangs at exit. #1756 repaired this for JDK 21 and later only.

**Run**: `python repro.py` with `JAVA_HOME` set to a JDK 17.

**Expected**: the process ends.

**Seen**: 3 of 3 runs on JDK 17. A thread dump shows `DestroyJavaVM` waiting while the Java thread `main`, which was the worker, is still listed. A plain script with only the start also hangs on JDK 11.

**Control**: a start on the main thread ends; a start on a worker ends if the main thread then calls into Java. A script that calls `shutdownJVM()` from the main thread also ends (run separately).

**Cause**: the worker stays attached as a non-daemon Java thread after it has ended. `initializeResources` in `jpype/_core.py` attaches it again as a daemon only for `getJVMVersion()[0] >= 21`. The exit handler calls `_jpype.shutdown` without first attaching the main thread.

**Versions**: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 17 and 11, Linux x86-64. On JDK 25 master is right.
