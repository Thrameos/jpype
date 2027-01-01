# dbapi2: connection.typeinfo fails for a driver that lists DISTINCT, STRUCT or DATALINK

Wrong: `connection.typeinfo` raises `DatabaseError` as a whole when the driver lists one of these types. Shown with a stand-in for the driver's metadata.

Run: `python repro.py` with `JAVA_HOME` set, `H2_JAR` and `SQLITE_JAR` naming the drivers.

Expected: a dictionary with the types that JPype knows.

Seen: `DatabaseError` for a metadata that lists STRUCT. 3 of 3 runs on master.

Control: `typeinfo` of H2.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
