# `in` on a Java collection lets a Java exception out

Wrong: `None in java.util.List.copyOf(x)` raises `NullPointerException`;
`1 in java.util.TreeMap({"a": 1})` and `1 in java.util.TreeSet(["a"])` raise
`ClassCastException`.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: `False`, as `None in [1]` and `1 in {"a": 1}` in Python, and as JPype already
answers for an object it cannot convert. Java's `contains` is allowed to throw, so this may be meant.
Seen: 3 of 3 runs.
Control: `None in java.util.ArrayList` and a str in the same `TreeMap`.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
