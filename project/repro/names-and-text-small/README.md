# Small faults of names and text

* `JClass("java.lang.String.")` finds `java.lang.String`.
* `ex.message()` of a Java exception without a message is the text `"None"`.
* `JProxy([A, B, C, ...])` gives the Java proxy the interfaces in another order, which changes
  from run to run.
* Packages `p.print` and `p.print_` share the Python name `print_`; the second cannot be
  reached through `JPackage`.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: not found; None; the given order; two packages.
Seen: 3 of 3 runs (the order is right by chance in some).
Control: the name without the dot, a message that is there.
Versions: JPype master and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
