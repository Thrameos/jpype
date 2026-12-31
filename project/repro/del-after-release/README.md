# A Java object used in __del__ after the collector released it

Wrong: in `__del__` of an object freed by the cycle collector, the Java object
can already be released: `str(obj)` gives "null" and method calls fail.
It depends on which of the two objects was made first.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the Java object is usable, as any attribute is in `__del__`.
Seen: 3 of 3 runs (Java object made first).
Control: the same code with the Java object made after its holder works.
Also String, Object, Class and exception objects; not arrays or boxed ints.
Versions: JPype 1.8.2.dev0 and 1.7.1 (there "Not a Java value"), Python 3.12,
JDK 25, Linux.
