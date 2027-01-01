# An int is ambiguous between a boxed type and a wider primitive type

Wrong: with `f(Integer)` and `f(long)`, or `f(Long)` and `f(double)`, `f(1)` raises
`TypeError: Ambiguous overloads`.  A regression from 1.7.1.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: `f(long)` and `f(double)`, as in Java (it widens before it boxes) and JPype 1.7.1.
Control: with `f(Long)` and `f(long)`, `f(1)` runs `f(long)`.
Versions: JPype 1.8.2.dev0, CPython 3.12, JDK 25, Linux x86-64.
