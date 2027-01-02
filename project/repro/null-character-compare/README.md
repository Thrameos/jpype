# An empty Character orders silently

Wrong: `c > null` for a boxed `Character` `c` returns False without an error.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: `TypeError`, as an empty `Integer` gives for `null < 1`.

Seen: False for `c > null` and `null < c`. 3 of 3 runs on master.

Control: two boxed `Character` of the same letter are equal.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
