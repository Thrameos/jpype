# An empty Character orders silently, and equals another empty one

Wrong: `c > null` for a boxed `Character` `c` returns False without an error. Two empty `Character` are equal; two empty `Integer` are not.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: an error for the order, and the same answer for `==` as the other boxed types give.

Seen: False for `c > null` and `null < c`; True for `null == null`, False for `Integer`. 3 of 3 runs on master.

Control: two boxed `Character` of the same letter are equal.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
