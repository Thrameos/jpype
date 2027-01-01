# A libjvm that is there but does not load is reported as not found

Wrong: `startJVM()` with a file that is there but is not a loadable library raises `OSError: [Errno 0] JVM DLL not found`. The reason of the system's loader is dropped.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the reason of the loader.

Seen: `[Errno 0] JVM DLL not found` for a file of 5000 zero bytes. 3 of 3 runs on master.

Control: the system's loader, asked for the same file, gives a reason.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
