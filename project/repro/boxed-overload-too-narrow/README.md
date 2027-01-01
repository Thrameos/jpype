# A small number picks the `Long` or `Float` overload over `Number` and `Object`

Wrong: with `f(Number)` and `f(Long)`, `f(1)`, `f(JInt(1))`, `f(JShort(1))` and `f(JByte(1))` run `f(Long)`.
With `f(Object)` and `f(Long)` the same calls run `f(Long)`.  With `f(Object)` and `f(Float)`, `f(1.5)` runs
`f(Float)`.  No error.  Java runs the `Number` or `Object` method each time.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the choice of Java.
Seen: 3 of 3 runs.  1.7.1 makes Java's choice, so this is a regression.
Control: the same calls made in Java, and `f(JLong(1))`, which is `f(Long)` everywhere.
Versions: JPype master (cbcc5e94), CPython 3.12, JDK 25, Linux x86-64.
