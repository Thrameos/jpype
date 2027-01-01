# A cast of an empty boxed value gives zero instead of an error

Wrong: with `n = JObject(None, java.lang.Integer)`, `JInt @ n` and `JLong @ n` are 0. Java throws `NullPointerException` for `(int) n`. The guide says that casting a null raises `TypeError`.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: an error.

Seen: 0 for `JInt @ n` and `JLong @ n`. 3 of 3 runs on master.

Control: `JInt(n)` raises.

Cause (from reading the code): for a null reference `PyJPClass_cast` hands the null to the conversion of the primitive type, which gives 0; it does not go through the unboxing that raises.

Versions: JPype master (`cbcc5e94`), CPython 3.12, JDK 25, Linux x86-64. On 1.7.1 the script shows nothing: its control fails there.
