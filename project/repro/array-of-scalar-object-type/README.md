# JArray.of with an object type on a 0-dimensional array names a class that is not found

Wrong: `JArray.of(numpy.array("x"), JString)` raises `Class Ljava.lang.String; is not found`.

Run: `python repro.py` with `JAVA_HOME` set (numpy needed).

Expected: the message of the primitive types for a 0-dimensional buffer.

Seen: `TypeError: Class Ljava.lang.String; is not found`. 3 of 3 runs on master.

Control: the same call with `JInt` says something else, and a small array converts.

Versions: JPype master (`cbcc5e94`), CPython 3.12, JDK 25, Linux x86-64. On 1.7.1 the script shows nothing: its control fails there.
