# An instance field can not be read through its class

**Wrong**: the user guide, section Classes, Get attribute: "Public instance methods and instance fields will produce a function that can be applied to a Java object to execute that method or access the field." For a field, `X.value` raises `AttributeError: Field is not static`.

**Run**: `python repro.py` with `JAVA_HOME` set.

**Expected**: a function, so that `X.value(x)` is the field of `x`, as `X.get(x)` is for a method.

**Seen**: 3 of 3 runs.

**Control**: the method through the class, and the field through the object.

**Cause**: `PyJPField_get` raises when there is no object and the field is not static (`native/python/pyjp_field.cpp`).

**Versions**: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
