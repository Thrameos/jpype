# A memoryview of a direct buffer can not be indexed

**Wrong**: the user guide, section Buffer classes: "Memory views of Java buffers are readable and writable." `memoryview(ByteBuffer)[0]` raises `NotImplementedError: memoryview: unsupported format >b`, and so does an assignment. An `IntBuffer` in native order fails the same way with `<i`.

**Run**: `python repro.py` with `JAVA_HOME` set.

**Expected**: the element.

**Seen**: 3 of 3 runs.

**Control**: `bytes()` of the same view reads the value.

**Cause**: `JPBuffer::JPBuffer` always puts `<` or `>` before the type code (`native/common/jp_buffer.cpp`), and `memoryview` indexes only native formats written without one. A buffer that is not in native order must keep its mark.

**Versions**: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
