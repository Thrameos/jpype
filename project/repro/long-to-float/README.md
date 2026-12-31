# A Java long converted to float is rounded twice

Wrong: a `long` given where Java wants a `float` goes through `double` first, so
some large values differ from `(float) n` by one step.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the value of Java's `(float) n`.
Seen: n = 2**60+2**36+1, its negative, and 2**54+2**30+1 differ for arguments
(`JLong` or `int`), `float[]` elements, static fields and `JFloat`, 3 of 3 runs.
Control: values that a `double` holds exactly agree with Java.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
