# dbapi2: description still shows the old result set after nextset()

Wrong:

- If `cursor.description` was read for the first result set, it still describes that one after a successful `nextset()`.
- After `nextset()` returned None, `description` gives the old columns if it was read before, and raises if it was not (it was case a of #1834).

Run: `python repro.py` with `JAVA_HOME` set, `H2_JAR` naming an H2 jar and the Derby jars in `DERBY_CLASSPATH`.

Expected: the columns of the current result set, and None when there is none, as PEP 249 says.

Seen: column `A` over the rows of column `B`; after the last set the old columns, or a driver error. 3 of 3 runs on master.

Control: `B`, if `description` was not read before `nextset()`.

Cause (from reading the code): `Cursor.nextset` closes the result set and does not reset it nor the cached description.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
