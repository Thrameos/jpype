# After a support jar that does not load, the next Java call crashes

Wrong: when `org.jpype.jar` is found but does not load, `startJVM()` raises, and `isJVMStarted()` stays True.  The
next `JClass()` ends the process (SIGSEGV or SIGABRT).  A JVM too old for the jar should take the same path (not tried).
Run: `python repro.py` with `JAVA_HOME` set.  The script copies `jpype` and puts a jar without classes beside it.
Expected: False, and `JVMNotRunning`.
Seen: 3 of 3 runs.
Control: the copy with no jar at all: `isJVMStarted()` is False.
Versions: JPype master (cbcc5e94) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
