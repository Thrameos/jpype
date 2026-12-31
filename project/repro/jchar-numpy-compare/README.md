# `JChar` compared with a numpy integer

Wrong: `JChar("a") == numpy.int64(97)` is False and `!=` is True, in both orders;
also for `int32` and `uint16`.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: True, as for `== 97`.
Seen: 3 of 3 runs.
Control: `JChar("a") == 97` and `== JInt(97)` are True.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
