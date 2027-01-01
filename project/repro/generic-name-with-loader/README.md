# `JClass("java.util.List<java.lang.String>", loader=...)` is not found

Wrong: a generic name works without `loader=` and raises `ClassNotFoundException` with it.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: `java.util.List`.
Seen: 3 of 3 runs.
Control: without `loader=`.
Versions: JPype master (cbcc5e94) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
