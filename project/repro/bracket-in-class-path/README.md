# `[` or `]` in the path of a class path folder or jar

Wrong: with a class folder such as `build[1]/classes`, `JClass` works but `from p import A`
and `JPackage("p").A` raise `RuntimeException: Failed to encode URI`.  With a jar such as
`lib[1].jar` the classes import, but `dir(package)` raises `Illegal character in path`.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: as for the same path without brackets.
Seen: 3 of 3 runs, folder and jar.
Cause: `JPypePackageManager.toURI` decodes the URI and builds it again; `[` and `]` are then
left as they are, which is not legal in a path.
Control: the same folder and jar without brackets; `from p import A` from the jar with them.
Versions: JPype master and 1.7.1, CPython 3.12, JDK 17 and 25, Linux x86-64.
