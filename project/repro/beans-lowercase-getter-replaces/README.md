# jpype.beans: getvalue() silently replaces the property of getValue()

Wrong: `getValue()` and `getvalue()` both become `value`, and one replaces the other. Any method that begins with `get` counts, so `gettysburg()` would become `tysburg`.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: only `get` before a capital letter makes a property.

Seen: `value` of a class with both reads `getvalue()`; `gettysburg()` becomes `tysburg`. 3 of 3 runs on master.

Control: with `getValue()` alone, `value` reads it.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
