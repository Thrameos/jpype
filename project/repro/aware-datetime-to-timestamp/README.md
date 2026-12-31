# A time zone is dropped when a datetime becomes a java.sql.Timestamp

The conversion passes year to microsecond to `java.sql.Timestamp` and ignores `tzinfo`, so the
wall-clock time is read in the JVM's zone. The result is another instant, with no error.

Run: `python repro.py` (`JAVA_HOME` set; the JVM is set to UTC).
Expected: 12:00 at +05:00 is 07:00Z.
Seen: 12:00Z, 18000 s late, 3 of 3 runs.
Control: a UTC datetime is right. In 1.8 `java.time.Instant` of the same value is right
(1.7.1 drops the zone there too).
A naive datetime is not covered here.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
