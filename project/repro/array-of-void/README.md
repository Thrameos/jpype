# `JArray.of` with `dtype=void`

Wrong: `JArray.of(a, dtype=java.lang.Void.TYPE)` raises `SystemError: ... returned NULL
without setting an exception`. `JArray(void)` raises `AttributeError` about `__name__`.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: a `TypeError` that names void.
Seen: 3 of 3 runs.
Control: `dtype=JInt` works; `Array.newInstance(void, 3)` raises `IllegalArgumentException`.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
