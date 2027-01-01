# A nested class named `class_` makes its outer class unusable

Wrong: with `public static class class_ {}` inside `Outer`, `JClass("rp.Outer")` raises
`AttributeError: Java class can't be set`.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: `Outer` works; the nested class stays reachable as `rp.Outer$class_`.
Seen: 3 of 3 runs.
Control: the same class with a nested class named `klass`.
1.7.1 raises on the first lookup only and then returns a class, so that part differs.
The open PR #1856 is reported to repair it, without a test.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
