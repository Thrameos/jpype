# `String.valueOf(bytearray)` reads the bytes as characters

Wrong: `java.lang.String.valueOf(bytearray(b"a\xff"))` takes the `char[]` overload and returns `a` followed by
U+00FF.  No warning (a `bytes` argument for `char[]` warns since #1586).
Run: `python repro.py` with `JAVA_HOME` set.
Expected: an error or the warning that `bytes` gives; Java, given a `byte[]`, takes `valueOf(Object)`.
Seen: 3 of 3 runs.
Control: `String.valueOf` of a `JArray(JByte)`.
Note: this may be a choice.
Versions: JPype master (cbcc5e94) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
