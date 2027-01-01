# @JImplementationFor cannot customize a class of another class loader

Wrong: for a class known only to a `URLClassLoader` that JPype has already seen, `@JImplementationFor("Hidden")` raises `TypeError: Class Hidden is not found`.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the class is customized, or the refusal says why.

Seen: `TypeError: Class Hidden is not found`. 3 of 3 runs on master.

Control: the same on a class of the class path.

Cause (from reading the code): the class hints are kept by name; for a class that exists, `registerClassImplementation` looks it up again with `JClass(classname)`.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
