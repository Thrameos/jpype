# TimestampFromTicks when the Python and Java time zones differ

Wrong: `TimestampFromTicks(t)` takes the local time of Python and builds the
`Timestamp` in the zone of the JVM, so `getTime()` is not the moment `t`.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: `getTime() == t * 1000`.
Seen: off by -5, +5 and +14 hours for three pairs of zones, 3 of 3 runs.
`TimeFromTicks` and `DateFromTicks` give Python's local time and date as JVM wall
time. All three show Python's local wall time when printed. A fraction of a
second in `t` is dropped.
Control: the same zone on both sides, and `java.sql.Timestamp(t * 1000)`.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
