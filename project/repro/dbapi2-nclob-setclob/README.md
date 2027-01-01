# dbapi2: an NClob parameter is bound with setClob

Wrong: a `java.sql.NClob` is bound with `setClob`, not `setNClob`. No loss of data was shown.

Run: `python repro.py` with `JAVA_HOME` set, `H2_JAR` and `SQLITE_JAR` naming the drivers.

Expected: the setter of `NCLOB`.

Seen: the setter chosen for the class of an `NClob` is `CLOB`. 3 of 3 runs on master.

Control: the setter chosen for a `Clob` is `CLOB`.

Versions: JPype master (`cbcc5e94`), CPython 3.12, JDK 25, Linux x86-64. On 1.7.1 the script shows nothing: its control fails there.
