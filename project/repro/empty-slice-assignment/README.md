# Slice assignment that is ignored

Wrong: `a[2:2] = [7, 8, 9]` and `a[4:1] = [7, 8, 9]` on an `int[]` do nothing and raise
nothing. On a null array `a[0:1] = [1]`, `a[:] = []` and reading `a[0:1]` do not raise.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: `ValueError` for the wrong length, as for any other length; an error for null.
Seen: all five, 3 of 3 runs. `len()` of the null array is 0.
Control: `a[1:3] = [7, 8, 9]` raises `ValueError`; `a[0] = 1` on the null array raises.
The user guide says the sequence must have the same length as the slice.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
