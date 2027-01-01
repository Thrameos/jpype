# JArray of something that is no class raises AttributeError about __name__

Wrong: `JArray(5)` and `JArray(object())` raise `AttributeError: ... has no attribute '__name__'`. So does `JArray(java.lang.Void.TYPE)` (it was in case 2 of #1824).

Run: `python repro.py` with `JAVA_HOME` set.

Expected: `TypeError`, as documented.

Seen: `AttributeError` for all three. 3 of 3 runs on master.

Control: `JArray(JInt)` works.

Cause (from reading the code): the last line of `_toJavaClass` in `jpype/_jarray.py` reads `tp.__name__` of the object that it refuses.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
