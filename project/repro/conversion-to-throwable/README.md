# A `JClass` passed where Java declares `Throwable`

Wrong: after a `JConversion` to `java.lang.Throwable` from another Java class is
registered, `take(Throwable)` accepts a `JClass`. Java receives a `java.lang.Class`
for which `Throwable.class.isInstance` is false.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: `TypeError`.
Seen: 3 of 3 runs.
Control: without the conversion the same call raises `TypeError`.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
