# dbapi2: fetch from another thread says that the cursor is closed

Wrong: `fetchone()` and `fetchall()` from another thread say `Cursor is closed`; the cursor is open.

Run: `python repro.py` with `JAVA_HOME` set and `H2_JAR` naming an H2 jar.

Expected: `Threading error`, as `execute()` says.

Seen: `Cursor is closed`. 3 of 3 runs on master.

Control: `execute()` from another thread.

Cause (from reading the code): `Cursor._check_executed` tests closed and thread in one condition with one message.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
