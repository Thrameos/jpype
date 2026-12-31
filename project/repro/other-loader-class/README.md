# A class from another class loader

Wrong: for a class known only to a `URLClassLoader`, `JArray(C)` and `C[2]` raise
`TypeError: Class [LHidden; is not found`, and `@JImplementationFor("Hidden")` raises
`TypeError: Class Hidden is not found` although the class was seen.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: they work as for a class on the class path.
Seen: all three, 3 of 3 runs.
Control: the same on a class of the class path; `java.lang.reflect.Array.newInstance`
works for both. `@JImplementationFor(C)`, with the class itself, raises for both.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
