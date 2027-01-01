# An error raised by the attribute of `@JConversion(attribute=)` is dropped

A conversion chosen by `attribute="payload"` looks the attribute up.  When a property raises,
any error at all, also `KeyboardInterrupt` or `MemoryError`, is cleared and the caller gets
"No matching overloads".

Run: `python repro.py` with `JAVA_HOME` set.
Expected: the error of the property (`hasattr` passes everything but `AttributeError`).
Seen: 3 of 3 runs, `TypeError`.
Cause (read): `JPAttributeConversion::matches` uses `JPPyObject::accept`, which clears.
Control: a property that returns is converted.
Versions: JPype master and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
