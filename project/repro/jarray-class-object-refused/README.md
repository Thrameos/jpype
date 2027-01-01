# JArray refuses a java.lang.Class object

Wrong: `JArray(java.lang.String.class_)` raises `AttributeError: 'java.lang.Class' object has no attribute '__name__'`. So does any `java.lang.Class` object, such as one from `Class.forName`. Found while splitting #1828; no issue had it.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the array class, as `JArray(java.lang.String)` gives.

Seen: `AttributeError` for both. 3 of 3 runs on master.

Control: `JArray(java.lang.String)` works.

Cause (from reading the code): `_toJavaClass` in `jpype/_jarray.py` means to pass a `java.lang.Class` instance through, but tests `isinstance(tp, _jpype._JClass)`, which is the test for a class wrapper. The error comes from the same last line as for `JArray(5)`, but here the object should be accepted.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
