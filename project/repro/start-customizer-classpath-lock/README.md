# A customizer that runs during startJVM() can not wait for a thread that reads the class path

Run: `python repro.py` with `JAVA_HOME` set (about 25 seconds).

Wrong: `startJVM()` holds JPype's class path lock while it loads its own classes, so `__jclass_init__` of a customizer
for such a class (here `java.lang.Exception`) that waits for a thread calling `getClassPath()` or `addClassPath()` hangs.
Expected: both finish, as for `onJVMStart` functions, which run after the lock is released.
Cause: `_jvm_start_locked` / `_releaseStartClassPathLock` (`_core.py`): released only before the initializers.
Control: the same customizer on a class first used after the start.
Versions: master (`cbcc5e94`) hangs 3 of 3; 1.7.1 does not (no lock).  CPython 3.12, JDK 25, Linux.
Weak: a contrived program.  Near #1799, which is the same wait on a Java lock.
