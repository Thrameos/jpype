# dbapi2: a new JDBCType, as its docstring suggests, gives KeyError

Wrong: a `JDBCType` made by the user, as the docstring suggests, gives `KeyError` from the default getter when a column has it. Shown with a stand-in for the metadata of the result set.

Run: `python repro.py` with `JAVA_HOME` set, `H2_JAR` and `SQLITE_JAR` naming the drivers.

Expected: the type works.

Seen: `KeyError` for a new type of code 1111111. 3 of 3 runs on master.

Control: a built in type.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
