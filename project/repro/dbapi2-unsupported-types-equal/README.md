# dbapi2: unsupported types compare equal to each other and to None

Wrong: `ASCII_STREAM == URL` and `ASCII_STREAM == None` are True.

Run: `python repro.py` with `JAVA_HOME` set and `H2_JAR` naming an H2 jar.

Expected: False.

Seen: True for both. 3 of 3 runs on master.

Control: `STRING == INTEGER` and `STRING == None` are False.

Cause (from reading the code): these types have no name, and `JDBCType.__eq__` asks whether the other object is in the list of names, which holds None.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
