# A slice of a byte[] or char[] is not equal to itself

Wrong: for a slice `c = a[0:2]` of a `byte[]` or a `char[]`, `c == c` is False.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: True.

Seen: False for `byte[]` and `char[]`. 3 of 3 runs on master.

Control: a whole `byte[]` equals itself, and a slice of an `int[]` equals itself.

Cause (from reading the code): `_JCharArray.__eq__` in `jpype/_jarray.py` calls `self.equals(self.__class__(other))`. Building an array from a slice copies it, so the Java object of the copy is compared with the whole array of `self`.

Versions: JPype master (`cbcc5e94`), CPython 3.12, JDK 25, Linux x86-64. It does not occur on 1.7.1.
