# A failed slice assignment to an object array keeps part of it

Wrong: `a[:] = values` on `Object[]`, `String[]`, a boxed array or `int[][]` raises for the
second value, and the first value is already written. This happens when a value is accepted
by type and fails while it is converted: an int too large, a str with a lone surrogate.
(A value of a wrong type is refused before anything is written.)
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the array is unchanged, as for a primitive array.
Seen: all four parts, 3 of 3 runs.
Control: the same assignment to an `int[]` raises and writes nothing.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.  1.7.1 refuses the boxed
case before writing; the other three are the same there.
