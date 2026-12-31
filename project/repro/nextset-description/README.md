# `description` of a second result set

Wrong: once `description` was read, after `nextset()` it still describes the first result
set, while the rows are those of the second.
Run: `python repro.py` with `JAVA_HOME` set and `HSQLDB_JAR` naming an HSQLDB jar.
Expected: the columns of the current result set (PEP 249).
Seen: column A for rows of column B, 3 of 3 runs.
Control: the same calls without reading `description` first give column B.
Versions: JPype 1.8.2.dev0 (1.7.1 fails earlier, in `nextset`), Python 3.12, JDK 25, Linux.
