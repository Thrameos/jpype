# Class lookup keeps the GIL while a class loader runs, so a Python callback under the loader's lock hangs

Wrong: the lookup keeps the GIL while it is in Java. A thread that holds the loader's lock and has already entered a Python listener cannot get the GIL, and the lookup cannot get the loader's lock. The JVM reports no deadlock.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: both threads finish.

Seen: a hang, with no Java level deadlock. 3 of 3 runs on master.

Control: the same with a listener written in Java.

Cause (from reading the code): the class lookup calls Java without releasing the GIL.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64. The old script did not hang with the GIL off (3.14t); this was not run again.
