# JArray(JInt)[0, 3] is refused although JArray(JInt)[0] works

Wrong: `JArray(JInt)[0, 3]` raises `TypeError: Invalid array definition`.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: an `int[0][3]`.

Seen: `TypeError: Invalid array definition`. 3 of 3 runs on master.

Control: `JArray(JInt)[2, 3]` and `JArray(JInt)[0]` work.

Versions: JPype master (`cbcc5e94`), CPython 3.12, JDK 25, Linux x86-64. On 1.7.1 the script shows nothing: its control fails there.
