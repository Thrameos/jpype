# `insert` of a Java list raises for an index outside the list

Wrong: `insert(100, 5)` and `insert(-100, 5)` on a Java list of three raise
`IndexOutOfBoundsException`.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: append, and put at the front, as a Python list does. Slices of Java lists are
already clamped this way (#1520).
Seen: 3 of 3 runs.
Control: `insert(3, 5)` appends.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
