# `index` of a Java list takes no `start` or `stop`

Wrong: `java.util.ArrayList([1, 2, 1]).index(1, 1)` raises `TypeError`.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: `2`, as for a Python list and for `collections.abc.Sequence`, which the class
is registered as.
Seen: 3 of 3 runs.
Control: `index(2)`, and `index(1, 1)` on a Python list.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
