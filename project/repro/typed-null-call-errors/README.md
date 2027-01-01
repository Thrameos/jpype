# A call on a typed null raises ValueError or NullPointerException, by the return type

Wrong: a method call on a typed null raises `ValueError` if the method returns an object, and `NullPointerException` if it returns an `int`.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: one type of error.

Seen: `ValueError` for `iterator()`, `NullPointerException` for `size()`. 3 of 3 runs on master.

Control: the method that returns an `int` raises `NullPointerException`, as in Java.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
