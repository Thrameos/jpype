# A `__del__` that is still running when Python finalizes aborts the process

Wrong: Java releases a proxy, its `__del__` runs on JPype's reference queue thread and sleeps past the 10 s that
the shutdown waits for that thread.  If finalization is still going on when it wakes, the process dies
(`PyGILState_Release: thread state ... must be current`, or SIGABRT).
Run: `python repro.py` with `JAVA_HOME` set; about 30 s.
Expected: exit status 0.
Seen: 3 of 3 runs.  Python before 3.14, glibc.
Control: the same without the slow finalizer that keeps finalization going.
Near #1761, which is about callbacks during `shutdownJVM()`.
Versions: JPype master (cbcc5e94) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
