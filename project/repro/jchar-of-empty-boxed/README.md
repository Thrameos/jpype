# JChar of an empty boxed value is U+0000 instead of an error

Wrong: `JChar(JObject(None, java.lang.Integer))` and `JChar(JObject(None, java.lang.Character))` are U+0000 (also named in #1809).

Run: `python repro.py` with `JAVA_HOME` set.

Expected: an error, as `JChar` of an empty `Double` gives.

Seen: `'\x00'` for both. 3 of 3 runs on master.

Control: `JChar` of an empty `Double` raises `TypeError`.

Cause (from reading the code): `PyJPChar_new` reads the number value of the empty object (`ord`), which is 0. It is not the cast operator of #1896.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
