# Class path: a name with [ ] in an entry that ends in * is read as a pattern

Wrong:

Every class path entry that ends in `*` is handed to `glob`, so `[1]` in it is read as a character set.

- `br[1]/*` finds nothing, as a string and in a list (it was part of #1803).
- `pat/x[1]*`, which `java` reads as the name of one file, loads `x1.jar` (it was case 2 of #1884).

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the jars of the folder `br[1]`; the name as it is written.

Seen: nothing; `x1.jar`. 3 of 3 runs on master.

Control: `addClassPath("br[1]/*")` finds the jars.

Cause (from reading the code): `_expandClassPath` in `jpype/_core.py` passes the entry to `glob.glob` without escaping it.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
