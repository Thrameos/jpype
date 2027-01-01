# Four faults of the types in `jpype.dbapi2`

Wrong: (a) a new `JDBCType`, as its docstring suggests, gives `KeyError` from the default getter.
(b) `connection.typeinfo` raises `DatabaseError` for a driver that lists DISTINCT, STRUCT or DATALINK (shown with
a stand-in for the metadata).  (c) an `NClob` is bound with `setClob`, not `setNClob` (no loss of data was shown).
(d) with `setters=SETTERS_BY_META`, SQLite gets no parameters.
Run: `python repro.py` with `JAVA_HOME` set, `H2_JAR` and `SQLITE_JAR` naming the drivers.
Expected: the type works; a dictionary; `NCLOB`; the row.
Seen: as described, 3 of 3 runs.
Control: a built in type; H2 `typeinfo`; `SETTERS_BY_TYPE`.
On 1.7.1 (c) does not appear: no setter is chosen at all.
Versions: JPype master (cbcc5e94) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
