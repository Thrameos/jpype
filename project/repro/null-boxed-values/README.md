# Comparing and casting an empty boxed value

Wrong: for `Integer` and `Double`, `null == JX(0)` is False but `JX(0) == null`
is True. `null < JX(0)` raises `TypeError`, `JX(0) > null` returns False.
`JChar(JObject(None, Integer))` returns `'\0'`. An empty `Character` orders
silently against a boxed `Character`, and equals another empty one (the other
two types do not).
Run: `python repro.py` with `JAVA_HOME` set.
Expected: one answer in both orders, and an error where Java has
`NullPointerException`.
Seen: 3 of 3 runs. `JInt(null)`: `NullPointerException` for Integer, else
`TypeError`. 1.7.1 also crashes (SIGSEGV) on `JInt` of the empty Integer.
Control: a boxed zero compares with 0 as expected; Java throws.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
