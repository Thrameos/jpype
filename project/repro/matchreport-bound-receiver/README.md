# matchReport() of a bound method says NONE for every overload

Wrong: `obj.method.matchReport(...)` leaves out the receiver, so it says NONE for every overload, also for the one that a call would run.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the overload that runs is marked.

Seen: NONE for every overload of `String("abc").substring`. 3 of 3 runs on master.

Control: the call `substring(1)` works.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
