# JArray.of: 2**31 or more leading items give a confusing Java exception

Wrong: the product of the leading dimensions is kept in an `int`. With 232 leading items `JArray.of` raises `ArrayIndexOutOfBoundsException`.

Run: `python repro.py` with `JAVA_HOME` set (numpy needed).

Expected: a clear error about the size.

Seen: `ArrayIndexOutOfBoundsException: Index 0 out of bounds for length 0`. 3 of 3 runs on master.

Control: a small array converts.

Versions: JPype master (`cbcc5e94`), CPython 3.12, JDK 25, Linux x86-64. On 1.7.1 the script shows nothing: its control fails there.
