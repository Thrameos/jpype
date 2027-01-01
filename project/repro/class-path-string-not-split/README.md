# startJVM loses jars when the class path is one string with a wildcard

Wrong: a class path given as one string is taken as one entry: `*` is expanded only if the string ends with it. `dir/*:x.jar` loses the folder; `x.jar:dir/*` and `dir/*:dir/*` lose everything, without an error.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: every jar named is found.

Seen: as described. 3 of 3 runs on master.

Control: the same entries as a list.

Cause (from reading the code): `_expandClassPath` in `jpype/_core.py` does not split a string at the path separator before it looks for `*`.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
