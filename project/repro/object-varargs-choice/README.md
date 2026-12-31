# `foo(Object)` against `foo(Object...)` with a `String[]`

Wrong: called with a `String[]`, JPype picks `foo(Object)`; Java picks `foo(Object...)`.
`java.util.List.of(array of two strings)` has 1 element, in Java 2.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the choice of Java.
Seen: 3 of 3 runs.
Control: the same calls made in Java.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
