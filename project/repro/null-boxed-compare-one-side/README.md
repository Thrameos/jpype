# Comparing an empty boxed number gives another answer in each order

Wrong: for `Integer` and `Double`, `null == JX(0)` is False but `JX(0) == null` is True. `null < JX(0)` raises `TypeError`, `JX(0) > null` returns False.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: one answer in both orders, and an error where Java has `NullPointerException`.

Seen: as described, for both types. 3 of 3 runs on master.

Control: a boxed zero compares equal to a boxed zero and not less than it.

Cause (from reading the code): `PyJPNumberLong_compare` and `PyJPNumberFloat_compare` look for null in `self` only; an empty `other` is compared by its number value 0.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
