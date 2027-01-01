# A NumPy array given where an int overload and an int... overload exist raises a scalar error

**Wrong**: `java.util.stream.IntStream.of(numpy.array([3, 1, 2], dtype=numpy.int32))` raises `TypeError: only integer scalar arrays can be converted to a scalar index`.  A list, an `array.array`, a `memoryview` and a Java `int[]` with the same values run `of(int...)`.  `int64` arrays and arrays of one or no element raise the same.

**Run**: `python repro.py` with `JAVA_HOME` set (needs numpy).

**Expected**: `of(int...)`, as for the other sequences.

**Seen**: 3 of 3 runs.

**Control**: `IntStream.of(array.array("i", [3, 1, 2])).sum()` and the same with a list give 6.

**Cause**: the conversion to `int` accepts any type with an `__index__` slot (`PyIndex_Check`), which `numpy.ndarray` has.  `of(int)` is then chosen over `of(int...)`, and converting raises (read in `jp_classhints.cpp`; the choice itself was not traced).

**Versions**: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
