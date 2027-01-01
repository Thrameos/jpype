# `dbapi2` type objects are equal with unequal hashes

Wrong: `STRING == CHAR` is True and their hashes differ, so a `type_code` from
`cursor.description` equals `STRING` but is not found in `{STRING, NUMBER}` or as a dict key.
The same holds for `TEXT`, `BINARY`, `NUMBER`, `FLOAT` and `DECIMAL` and their members.
Run: `python repro.py` with `JAVA_HOME` set and `H2_JAR` naming an H2 jar.
Expected: equal objects have equal hashes (or the type objects cannot be hashed).
Seen: as described, 3 of 3 runs.
Control: `code in (STRING, NUMBER)` and `code == STRING` are True; `{STRING: 1}[STRING]` works.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
