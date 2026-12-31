# The exception of `compareTo` is replaced

Wrong: when `compareTo` throws, `a < b` (also `<=`, `>`, `>=`) raises
`TypeError: Unable to compare` with no cause or context.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the Java exception, or a chain that holds it.
Seen: 3 of 3 runs.
Control: `a.compareTo(b)` raises the Java exception with its message.
The changelog (1.5.0) says Java exceptions in inequality comparisons become
`TypeError`: the type is chosen; losing the original is not mentioned.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
