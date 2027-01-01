# Assigning items to an empty slice of a Java array is ignored without an error

Wrong: `a[2:2] = [7, 8, 9]` and `a[4:1] = [7, 8, 9]` on an `int[]` do nothing and raise nothing.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: `ValueError` for the wrong length, as for any other length; the guide says the sequence must have the length of the slice.

Seen: both are ignored. 3 of 3 runs on master.

Control: `a[1:3] = [7, 8, 9]` raises `ValueError`.

Cause (from reading the code): `PyJPArray_assignSubscript` returns at once when the slice is empty, before the length of the value is looked at.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
