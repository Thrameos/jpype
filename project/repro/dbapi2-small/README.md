# Small faults of `jpype.dbapi2`

Wrong: (a) after `nextset()` returned None, `description` gives the old columns or raises.
(b) a short `types=` raises `IndexError`, a long one is accepted.
(c) `ASCII_STREAM == URL` and `ASCII_STREAM == None` are True.
Run: `python repro.py` with `JAVA_HOME` set and `H2_JAR` naming an H2 jar.
Expected: None; a DB-API error; False.
Seen: as described, 3 of 3 runs. On 1.7.1 `types=` fails always. A new `JDBCType` works.
Control: a statement with no result; a wrong parameter count; `STRING != INTEGER`.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
