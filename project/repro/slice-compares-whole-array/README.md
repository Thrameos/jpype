# == on a slice of a Java array compares the whole array

Wrong: `==` on a slice compares the Java object behind it, which is the whole array. For `c = a[0:2]`, `c == a` is True although the lengths differ, and `a[0:1] == a[2:3]` is True.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: False.

Seen: True for both on an `int[]`. 3 of 3 runs on master.

Control: two different whole arrays are not equal, and an array equals itself.

Cause (from reading the code): a slice's Java object is the whole array, and `PyJPObject_compare` compares the Java objects.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
