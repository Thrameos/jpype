# A boxed value is not widened to a wider primitive

Wrong: `Math.sqrt(x)`, where `x` is a `java.lang.Integer` read from a Java list, raises
`TypeError: No matching overloads`.  With `f(double)` and `f(Object...)`, `f(x)` runs the
variable-arity method with no error.  Java unboxes and widens.
`Byte`, `Short`, `Integer`, `Long` and `Float` are taken only by their own primitive.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the choice of Java.
Seen: 3 of 3 runs.
Control: `Math.sqrt(4)` works; Java itself is called for the expected answers.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
