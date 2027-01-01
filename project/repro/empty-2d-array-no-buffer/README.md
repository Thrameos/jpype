# A Java 2-D array with no rows or empty rows gives no buffer

**Wrong**: an `int[][]` with no rows, or with rows of length 0, cannot be read as a buffer: `memoryview` raises `BufferError: Java array buffer is not rectangular primitives`.  `numpy.asarray` of one with no rows gives `float64` and not `int32`, without an error.

**Run**: `python repro.py` with `JAVA_HOME` set.

**Expected**: an empty buffer of `int`, as an empty `int[]` gives.

**Seen**: 3 of 3 runs for `memoryview`.  The `float64` was seen with numpy in a separate run.

**Control**: a 2x2 array gives a view of shape (2, 2).

**Cause**: `JPypeContext.collectRectangular` returns null for any length of 0 (read in the code).  numpy then reads the array as a sequence.

**Versions**: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
