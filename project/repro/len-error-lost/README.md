# An exception from `__len__` is replaced by a conversion `TypeError`

Wrong: a sequence whose `__len__` raises, passed where Java wants an array, gives
a `TypeError` about the conversion. The exception is in neither cause nor context.
If `__len__` raises only once, the call can go on with another overload.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the exception of `__len__`.
Seen: 3 of 3 runs.
Control: `JArray(JInt)(x)`, slice assignment, `bytes(x)` and `sorted(x)` raise it;
the same object with a working `__len__` is accepted.
Versions: JPype 1.8.2.dev0 (3 runs) and 1.7.1 (1 run), Python 3.12, JDK 25, Linux.
