# count() of a Java List gives 0 for a numpy integer or an IntEnum that `in` finds

Wrong: for a Java list, `count(numpy.int64(1))` and `count` of an `IntEnum` give 0 while `in` is True.

Run: `python repro.py` with `JAVA_HOME` set (numpy needed).

Expected: the number of elements, as a Python list gives.

Seen: 0, with `in` True. 3 of 3 runs on master.

Control: `count(1)`, and a Python list.

Versions: JPype master (`cbcc5e94`), CPython 3.12, JDK 25, Linux x86-64. On 1.7.1 the script shows nothing: its control fails there.
