# JArray with a class name as a string does not find the names that JClass finds

Wrong: `JArray("int")` and `JArray("java.util.Map.Entry")` raise `ClassNotFoundException`, and so does `JArray("no.Such")` where `TypeError` is documented.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the names that `JClass` accepts, and `TypeError` for an unknown one.

Seen: `java.lang.ClassNotFoundException` for all three. 3 of 3 runs on master.

Control: `JArray(JInt)`, `JArray("java.util.Map$Entry")`, `JClass` of the same names.

Cause (from reading the code): `_toJavaClass` in `jpype/_jarray.py` hands a string to `java.lang.Class.forName`, not to the lookup of `JClass`.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
