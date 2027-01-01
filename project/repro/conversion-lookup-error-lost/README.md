# An error raised by the attribute of a conversion is lost: __fspath__, and @JConversion(attribute=)

Wrong: JPype looks up the attribute that selects a conversion and clears every error of that lookup. `java.io.File(p)`, where `p.__fspath__()` raises `KeyError`, raises `TypeError: No matching overloads`. A `@JConversion(attribute="payload")` whose property raises, also with `KeyboardInterrupt`, ends in the same `TypeError`.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the error of the lookup or of `__fspath__`.

Seen: `TypeError` with no cause, for `__fspath__()` and for the property of `@JConversion(attribute=)`. 3 of 3 runs on master.

Control: `os.fspath(p)` raises the `KeyError`; a property that returns is converted.

Cause (from reading the code): `JPAttributeConversion::matches` uses `JPPyObject::accept`, which clears the error.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
