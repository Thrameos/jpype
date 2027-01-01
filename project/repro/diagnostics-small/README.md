# Small faults of messages, reports and error types

Wrong: (a) `method.matchReport()` on a bound method says NONE for every overload; it prints parameters without a
separator and a derived match as UNKNOWN.  (b) a `libjvm` that is there but does not load is reported as
`[Errno 0] JVM DLL not found`.  (c) a call on a typed null raises `ValueError` for a method that returns an object
and `NullPointerException` for one that returns an int.  (d) an anonymous subclass of a local class is called
`null$Anonymous`.  (e) private: `_canCast` is False for a derived match.  (f) private:
`_jpype.enableStacktraces()` with a failing `__bool__` gives `SystemError`.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: a working report; the reason; one error type; a name; True; the error of `__bool__`.
Seen: 3 of 3 runs.
Control: one working case beside each.
Versions: JPype master (cbcc5e94) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
