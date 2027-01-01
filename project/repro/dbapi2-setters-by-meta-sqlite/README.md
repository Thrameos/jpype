# dbapi2: SETTERS_BY_META does not work with SQLite

Wrong: with `setters=SETTERS_BY_META`, a statement with parameters fails on SQLite.

Run: `python repro.py` with `JAVA_HOME` set, `H2_JAR` and `SQLITE_JAR` naming the drivers.

Expected: the row is written, or the documentation names the limit.

Seen: the insert raises. 3 of 3 runs on master.

Control: the same insert with `SETTERS_BY_TYPE`.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
