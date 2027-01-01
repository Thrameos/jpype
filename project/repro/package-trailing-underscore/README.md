# A Java package whose name ends in an underscore after a keyword cannot be reached

Wrong: a Java package `com.foo.class_` cannot be reached by `import` or `JPackage`. Likewise, of the packages `rp.print` and `rp.print_` the second cannot be reached through `JPackage` (this case was in the script of #1947 and #1948).

Run: `python repro.py` with `JAVA_HOME` set.

Expected: both are reached, as `JClass` reaches their classes.

Seen: `AttributeError` (no attribute `class`); `rp` lists one entry `print_`. 3 of 3 runs on master.

Control: the same forms on the package `com.foo.klass`, and `JClass`.

Cause (from reading the code): a trailing underscore after a Python keyword is always taken off (`JPypeKeywords.unwrap`), so the name as it is written is never tried.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
