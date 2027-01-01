# `Math.abs(2**40)` chooses the `int` method and overflows

Wrong: a Python `int` too large for a Java `int` still selects the `int` overload, and the
conversion then raises `OverflowError: Cannot convert value to Java int`.  A `long` overload
takes the value.  The user guide's type table says an `int` converts only if the value fits.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the `long` method.
Seen: 3 of 3 runs.
Control: `Math.abs(-1)` and `Math.abs(JLong(2**40))` work.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
