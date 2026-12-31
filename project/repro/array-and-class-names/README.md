# Errors for bad or unusual class names given to `JArray` and `JClass`

Wrong: `JClass(".")` raises `ArrayIndexOutOfBoundsException`; `JArray(5)` raises
`AttributeError`; `JArray("no.Such")` raises `ClassNotFoundException`;
`JArray("int")` and `JArray("java.util.Map.Entry")` are not found.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: `TypeError` as documented, and the names `JClass` accepts.
Seen: as described, 3 of 3 runs.
Control: `JArray(JInt)`, `JClass("int")`, `JArray("java.util.Map$Entry")`, unknown `JClass`.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
