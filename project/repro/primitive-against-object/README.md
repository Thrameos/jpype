# `f(long)` beside `f(Object)` is ambiguous for an `int`

Wrong: with `f(long)` and `f(Object)`, calls with a Python `int`, `JInt` or `JShort` raise
`TypeError: Ambiguous overloads`.  The same holds for `x.equals(1)` with `equals(int)`.
Java runs the primitive method.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the choice of Java.
Seen: 3 of 3 runs.
Control: `f(JLong(1))` runs `f(long)`; Java itself is called for the expected answers.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
