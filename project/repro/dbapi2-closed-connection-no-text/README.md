# dbapi2: a closed connection raises ProgrammingError with no text

Wrong: `commit()` or `cursor()` of a closed connection raises `ProgrammingError` with an empty message.

Run: `python repro.py` with `JAVA_HOME` set and `H2_JAR` naming an H2 jar.

Expected: a message.

Seen: an empty message. 3 of 3 runs on master.

Control: a cursor of the closed connection says `Cursor is closed`.

Cause (from reading the code): `Connection._validate` raises `ProgrammingError` without an argument.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
