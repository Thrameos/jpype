# Slices of a null Java array are read and assigned without an error

Wrong: on a null array, `a[0:1] = [1]`, `a[:] = []` and reading `a[0:1]` do not raise. `len(a)` is 0.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: an error for null, as `a[0] = 1` gives.

Seen: all three go through. 3 of 3 runs on master.

Control: `a[0] = 1` on the null array raises.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
