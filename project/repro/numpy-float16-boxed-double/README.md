# A np.float16 scalar becomes java.lang.Double, not java.lang.Float

**Wrong**: the user guide, section Supported NumPy Types: "`np.float16` will be automatically converted to `float32` (`java.lang.Float` or `float[]`) during the transfer to Java." Where Java takes an `Object`, it arrives as `Double`.

**Run**: `python repro.py` with `JAVA_HOME` set.

**Expected**: `java.lang.Float`, as for `np.float32`.

**Seen**: 3 of 3 runs.

**Control**: `np.float32` arrives as `Float`.

**Cause**: `JPConversionBoxDouble::convert` picks `Float` only for the type name `numpy.float32` (`native/common/jp_classhints.cpp`).

**Versions**: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64, NumPy 2.6.
