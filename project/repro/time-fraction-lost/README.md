# Fractions of a second are lost for java.sql.Time

Wrong: fractions of a second are dropped from `datetime.time` to `java.sql.Time` and back.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the fraction kept or refused.

Seen: 0 milliseconds and 0 microseconds. 3 of 3 runs on master.

Control: `java.sql.Timestamp` keeps the fraction.

Cause (from reading the code): `_toTime` in `jpype/protocol.py` passes hour, minute and second only, and `_JSQLTime._py` reads only those.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
