# `description` after a successful `nextset()`

Wrong: once `description` was read, after `nextset()` it still describes the first result
set, while the rows are those of the second.
Run: `python repro.py` with `JAVA_HOME` set and the Derby jars in `DERBY_CLASSPATH`.
Expected: the columns of the current result set (PEP 249).
Seen: column A for rows of column B.
Control: the same calls without reading `description` first give column B.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Derby 10.15, Linux.
