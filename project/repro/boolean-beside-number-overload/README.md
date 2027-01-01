# `JBoolean` picks `f(Number)` over `f(Object)` and then fails

Wrong: with `f(Number)` and `f(Object)`, `f(JBoolean(True))` picks `f(Number)` and raises `TypeError: No matching
overloads found for constructor java.lang.Long(JBoolean)`.  Java runs `f(Object)`.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: `f(Object)`.
Seen: 3 of 3 runs.
Control: the call in Java.
Versions: JPype master (cbcc5e94) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
