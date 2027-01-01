# JArray.of() of a float16 array raises

**Wrong**: the user guide, section Supported NumPy Types: "`np.float16` will be automatically converted to `float32` (`java.lang.Float` or `float[]`) during the transfer to Java." `JArray.of(a)` raises `TypeError: 'e' type code not supported without dtype specified`.

**Run**: `python repro.py` with `JAVA_HOME` set.

**Expected**: a `float[]`.

**Seen**: 3 of 3 runs.

**Control**: the same values as `float32`, and `float16` with `dtype=JFloat`.

**Cause**: the switch on the buffer format in `PyJPModule_convertBuffer` has no `'e'` (`native/python/pyjp_module.cpp`). The converter itself knows it.

**Versions**: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64, NumPy 2.6.
