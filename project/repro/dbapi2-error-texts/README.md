# Wrong or empty error texts in `jpype.dbapi2`

Wrong: (a) `rollback()` with autocommit on says `('Autocommit is enabled', True)`.
(b) a closed connection raises `ProgrammingError` with no text.
(c) `fetch*()` from another thread says "Cursor is closed"; the cursor is open.
(d) `callproc(name, 5)` says "parameters must be sequence, not 'str'".
Run: `python repro.py` with `JAVA_HOME` set and `H2_JAR` naming an H2 jar.
Expected: "Autocommit is enabled"; a text; "Threading error"; "not 'int'".
Seen: as described, 3 of 3 runs. The exception classes are right.
Control: `commit()`; a closed cursor; `execute()` from another thread; a procedure name of 5.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
