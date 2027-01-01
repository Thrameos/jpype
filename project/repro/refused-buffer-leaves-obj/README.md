# A refused buffer request leaves view->obj unset

Run: `python repro.py` with `JAVA_HOME` set.

Wrong: when a Java array or buffer refuses a buffer request, `view->obj` keeps whatever the caller's `Py_buffer` held.
Expected: NULL (C API, buffer protocol: on failure the exporter must set `view->obj` to NULL).
Effect: no crash in any caller we know of. `memoryview()` clears the field itself. Only code that calls `PyBuffer_Release()` after a failed request would release a wild pointer. `bytes` in CPython leaves the field unset too.
Cause: `PyJPArray_getBuffer`, `PyJPArrayPrimitive_getBuffer` (`pyjp_array.cpp`) and `PyJPBuffer_getBuffer` (`pyjp_buffer.cpp`) return -1 without setting it.
Control: a refused request on a `memoryview` leaves NULL.
Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12; master on 3.14.10 free-threaded; JDK 25, Linux x86-64.
