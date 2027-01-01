# `Cursor.nextset()` does not check the cursor or the thread

Wrong: `nextset()` on a closed cursor, before `execute()`, or after an insert raises `AttributeError: 'NoneType'
object has no attribute 'close'`.  From another thread it returns None where `fetchone()` raises.
Run: `python repro.py` with `JAVA_HOME` set and `H2_JAR` naming an H2 jar.
Expected: a DB-API error in all cases, as PEP 249 and the docstring say.
Seen: 3 of 3 runs.
Control: `fetchone()` from another thread raises `ProgrammingError`.
Versions: JPype master (cbcc5e94) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
