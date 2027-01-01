# A buffer with suboffsets is read wrongly by slice assignment and by the array constructor

Wrong: `a[:] = memoryview(x)` and `JArray(JInt)(memoryview(x))`, where `x` has a suboffset on
its only axis, take element 0 through its pointer and read the others from the memory after
that pointer.  `[1, 2, 3]` arrives as `[1, 3, 1734437990]`: silently wrong, and a read past
the allocation.

Run: `python repro.py` with `JAVA_HOME` set (needs CPython's `_testbuffer` module).
Expected: the values of the buffer.
Cause: `setArrayRange` of the primitive types adds the suboffset once and then steps by the
stride.
Relation: #1772 and #1841 cover `JArray.of`.  Both say that `setArrayRange` has the same
pattern but cannot be reached, because the exporter has no `len()`.  A `memoryview` of it has.
Control: the same values in an `array.array`.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
