# A datetime without a zone is read as UTC for `Instant` and as local time for `Timestamp`

The same naive `datetime` becomes two different instants, by the type of the parameter:
`java.time.Instant` reads it as UTC, `java.sql.Timestamp` in the JVM's zone.  Python's own
`datetime.timestamp()` reads it as local time.  Neither the user guide nor `doc/dbapi2.rst` says
either rule; only a comment in `jpype/protocol.py` states the one for `Instant`.

Run: `python repro.py` with `JAVA_HOME` set.  The JVM is set to America/Los_Angeles.
Expected: one rule, or the difference written down.
Seen: 7 hours apart.
Control: with the JVM in UTC the two agree.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
