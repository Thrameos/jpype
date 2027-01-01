# JProxy and @JImplements refuse a Java class instance

**Wrong**: the user guide, section JProxy: "The first argument is the interface to be implemented. This may be either a string with the name of the interface, a Java class, or a Java class instance." `JProxy(Runnable.class_, ...)` raises `TypeError: 'java.lang.Class' is not a Java interface`, and so does `@JImplements(Runnable.class_)`.

**Run**: `python repro.py` with `JAVA_HOME` set.

**Expected**: a proxy of the interface.

**Seen**: 3 of 3 runs.

**Control**: the wrapper and the string work.

**Cause**: `_convertInterfaces` in `jpype/_jproxy.py` converts strings only; a `java.lang.Class` object is not a `JClass`. The same shape as #1877, in another function.

**Versions**: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
