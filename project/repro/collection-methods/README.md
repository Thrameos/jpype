# Java List and Map against Python list and dict

Wrong: `count(numpy.int64(1))` and `count` of an `IntEnum` give 0 while `in` is True.
`extend` and `+=` refuse a generator or dict. A missing tuple key `(1, 2)` or `()`
raises `TypeError`, not `KeyError`.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: what Python's `list` and `dict` do.
Seen: as described, 3 of 3 runs. On 1.7.1 `+=` adds one element, so that part differs.
Control: `count` of an int, `extend` of a list, a missing string key.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
