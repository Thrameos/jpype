# addClassPath("dir/*") stops at the first jar the locale can not encode

Run: `python repro.py` with `JAVA_HOME` set (the script sets `LC_ALL=C` itself).

Wrong: after `startJVM()`, one such name makes `addClassPath("dir/*")` raise `InvalidPathException`, and the jars that
`glob` returns after it are not added (7 of 12 missing here; the number follows the order of the folder).
Expected: the other jars are added, as `startJVM()` does with #2038.
Cause: the loop in `addClassPath` (`_classpath.py`).
Control: the same folder without that name.
Versions: master (`cbcc5e94`) and 1.7.1, 3 of 3, CPython 3.12, JDK 25, Linux x86-64.
Near: #1941 / #2038, which says `addClassPath()` with such a name still raises.
