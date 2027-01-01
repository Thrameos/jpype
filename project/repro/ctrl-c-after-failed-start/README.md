# After a failed start with interrupt=False, Ctrl-C ends the process

**Wrong**: when `startJVM(interrupt=False)` fails after the JVM was created, the process goes on, but the next Ctrl-C (SIGINT) ends it with status 130. There is no `KeyboardInterrupt`, and no `finally` runs.

**Run**: `python repro.py` with `JAVA_HOME` set.

**Expected**: `KeyboardInterrupt`, as without a JVM and as after a good start.

**Seen**: 3 of 3 runs. The failure used here is an `org.jpype.jar` without its classes.

**Control**: without a start, and after a good start with `interrupt=False`, Ctrl-C raises `KeyboardInterrupt`.

**Cause**: the JVM installs its own SIGINT handler when it is created. JPype replaces it later, from the Java side of the start (`JPypeSignal.installHandlers`), which a start that failed early never reaches (read in the code).

**Versions**: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
