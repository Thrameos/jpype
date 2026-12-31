# `JClass` with a nested generic name

Wrong: `JClass("java.util.List<java.util.Map<java.lang.String,java.lang.Object>>")`
raises `TypeError: ... length mismatch`; commas of the inner type are counted.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the `List` class.
Seen: `TypeError`, 3 of 3 runs.
Control: the inner `Map` name alone and `List<List<String>>` work.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
