# A float subclass's __eq__ is not called when a JChar is on the left

**Wrong**: `JChar("a") == F(97)`, where `F` is a float subclass with its own `__eq__`, compares the numbers and does not call it.  It is seen only with such a subclass.

**Run**: `python repro.py` with `JAVA_HOME` set.

**Expected**: `F.__eq__`, as for an int or a str on the left.

**Seen**: 3 of 3 runs.

**Control**: `97 == F(97)` and `"a" == F(97)` call `F.__eq__`.

**Cause**: `PyJPJChar_compare` calls the comparison of `float` itself (read in the code).

**Versions**: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
