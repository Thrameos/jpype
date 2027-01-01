# A Python error in a callback ends the process when the Java heap is full

Wrong: Java calls a Python proxy, and the proxy raises while the Java heap is full.  The process
ends with JPype's message "An unexpected error occurred while JPype was converting a Python
exception into its Java equivalent (JPPythonError::toJava)".

Run: `python repro.py` with `JAVA_HOME` set.
Expected: an exception in the caller, such as `java.lang.OutOfMemoryError`.
Cause: the Python error travels in a Java exception, and there is no room to make it.  Java
throws an `OutOfMemoryError` there, and `JPPythonError::toJava()` has no handler for it.
Control: the same callback with room in the heap raises `ValueError` in the caller.
Versions: JPype 1.8.2.dev0, CPython 3.12, JDK 25, Linux x86-64.
