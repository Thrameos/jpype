# Parts of a time or date lost or refused

Wrong: fractions of a second are dropped from `datetime.time` to `java.sql.Time` and back.
A `datetime` given for a `java.sql.Date` loses its time silently, and is ambiguous
between `Date` and `Timestamp` overloads.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the fraction kept or refused; the `Timestamp` overload chosen.
Seen: as described, 3 of 3 runs.
Control: `Timestamp` keeps the fraction; a `date` picks the `Date` overload.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
