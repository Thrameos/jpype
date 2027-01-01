# `==` between a `char[]` or `byte[]` and an int raises

Wrong: `JArray(JChar)("abc") == -1` raises `ValueError: Array size invalid`. The other
operand is given to the array constructor, where an int is a length. So `== 10**6` builds an
array of that length before answering False, and a huge int raises `OutOfMemoryError`.
`in` and `list.index` over a list that holds such an array raise too.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: False, as for any two unlike objects.
Seen: all five parts, 3 of 3 runs.
Control: `int[] == -1`, `char[] == 1.5` and `== None` are False.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
