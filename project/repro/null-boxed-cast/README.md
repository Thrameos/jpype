# A cast of an empty boxed value gives zero

Wrong: with `n = JObject(None, java.lang.Integer)`, `JInt @ n` and `JLong @ n` are 0 and `JChar(n)` is U+0000.
Java throws `NullPointerException` for `(int) n`, and so does `JInt(n)`.  The guide says that casting a null
raises `TypeError`.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: an error.
Seen: 3 of 3 runs.
Control: `JInt(n)` raises.
Versions: JPype master (cbcc5e94), CPython 3.12, JDK 25, Linux x86-64.  1.7.1 gives the same three values; there the
control `JInt(n)` crashes, so the script reports "control failed".
