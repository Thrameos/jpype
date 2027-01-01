# `==` on a slice of a Java array

Wrong, for a slice `c = a[0:2]`:

* For `byte[]` and `char[]`, `c == c` is False, and `c == a` is True.  1.7.1 has `c == c` True; by the
  history of the source this part changed in 1.8.0.
* For other types, `c == a` is True although the lengths differ, and `a[0:1] == a[2:3]` is True.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: a slice equals itself, and does not equal an array with other content.
Cause (read): a slice's Java object is the whole array, and `==` compares Java objects.  For
`byte[]` and `char[]`, `__eq__` builds a new array from the other operand, which since 1.8.0 copies
a slice.
Near: #1643 (a slice passed to Java passes the whole array); #1815 (`!=` on `char[]`).
Control: a whole array equals itself, and an `int[]` slice equals itself.
Versions: JPype 1.8.2.dev0 and 1.7.1 (second part only), CPython 3.12, JDK 25, Linux x86-64.
