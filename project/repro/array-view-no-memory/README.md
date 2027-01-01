# memoryview of a Java array reads address 0 when the JVM has no memory for the copy

Wrong: when `Get<Type>ArrayElements` returns null, `memoryview(java_array)` still makes a view.
Reading it ends the process with SIGSEGV instead of raising `MemoryError`.

Run: `python repro.py` with `JAVA_HOME` set (Linux, needs gcc: a small `LD_PRELOAD` library
makes that one allocation fail).
Expected: `MemoryError`.
Cause: `getView` of the primitive types does not test the pointer.
Control: the same with the library loaded and nothing armed.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
