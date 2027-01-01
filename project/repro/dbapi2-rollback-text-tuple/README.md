# dbapi2: the error text of rollback() with autocommit on is a tuple

Wrong: `rollback()` with autocommit on says `('Autocommit is enabled', True)`.

Run: `python repro.py` with `JAVA_HOME` set and `H2_JAR` naming an H2 jar.

Expected: `Autocommit is enabled`.

Seen: the tuple. 3 of 3 runs on master.

Control: `commit()` says `Autocommit is enabled`.

Cause (from reading the code): `Connection.rollback` passes `self.autocommit` to the exception as a second argument.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
