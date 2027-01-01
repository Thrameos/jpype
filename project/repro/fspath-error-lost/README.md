# The exception of `__fspath__` is lost when a path is passed to Java

Wrong: `java.io.File(p)`, where `p.__fspath__()` raises `KeyError`, raises `TypeError: No matching overloads`
with no cause.  The same for a property named `__fspath__`.  The conversion to `java.nio.file.Path` was not run.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the `KeyError`.
Seen: 3 of 3 runs.
Control: `os.fspath(p)` raises it.
Versions: JPype master (cbcc5e94) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
