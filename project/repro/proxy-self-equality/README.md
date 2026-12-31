# A proxy with convert=True is not equal to itself

Wrong: `r.equals(r)` is False in Java for `JProxy(..., inst=obj, convert=True)`
and for a lambda passed as a `Runnable`, so `ArrayList.contains` and `remove`
do not find the element just added. `hashCode` is stable.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: True.
Seen: False for equals, contains and remove, 3 of 3 runs.
Control: the same object with `convert=False` gives True. A proxy made from a
`dict` with `convert=True` also gives True.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
