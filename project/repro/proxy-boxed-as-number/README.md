# A `@JImplements` object with `__float__` or `__index__` reaches Java as a number

Wrong: an object of a `@JImplements(java.lang.Runnable)` class that also defines `__float__` (or `__index__`),
added to an `ArrayList` or passed as `Object`, arrives as a `java.lang.Double` (or `Long`).  The proxy is gone,
without an error.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the proxy, as for a class without these methods.
Seen: 3 of 3 runs.
Control: the same class without the number methods.
Versions: JPype master (cbcc5e94) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
