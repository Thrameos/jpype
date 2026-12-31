# Operations that keep the GIL deadlock with a Java lock

Wrong: a Java thread holds a lock and calls Python; the Python thread, inside
`str`, `hash`, `==`, `!=`, `<`, `%s`, f-string, dict key, `str(exception)` or
the first use of a class with a static initializer, waits for that lock with
the GIL.  Neither moves; SIGTERM did not end such a process.
Run: `python repro.py` with `JAVA_HOME` set (about 40 s).
Expected: every operation finishes, as a method call does.
Seen: 13 of 27 operations hang (20 s limit), 3 of 3 runs, same set each time.
Control: the same with no Python call under the lock: all 27 finish.
Finished: `obj.ping()`, `repr`, len, bool, indexing, `in`, iteration, `with`.
Versions: JPype 1.8.2.dev0 and 1.7.1 (same set), Python 3.12, JDK 25, Linux.
