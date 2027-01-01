# A Java exception ends the process when the Java heap is full

Wrong: Java throws an exception of a class that Python has not seen yet while the Java heap is
full.  Python gets no exception: the process ends with JPype's message "An unexpected error
occurred while converting a Java exception back to Python (JPJavaError::toPython)".

Run: `python repro.py` with `JAVA_HOME` set.
Expected: an exception in Python, such as `java.lang.OutOfMemoryError`.
Cause: to convert the exception JPype makes the wrapper of its class, which needs memory in
Java.  Java throws an `OutOfMemoryError` there, and `JPJavaError::toPython()` has no handler for
a second Java exception.
Control: the same exception with room in the heap arrives as `Unseen`.
Versions: JPype 1.8.2.dev0, CPython 3.12, JDK 25, Linux x86-64.
