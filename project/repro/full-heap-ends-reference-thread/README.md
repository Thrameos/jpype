# A full Java heap ends JPype's reference thread, and nothing is released after that

Wrong: when the Java heap is full for a moment, the thread "Python Reference Queue" ends with
`OutOfMemoryError`.  It is not started again.  From then on every Python object that was given to
Java is kept until the JVM shuts down, also when the heap has room again and Java has dropped it.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: the 200 Python objects are released after Java drops them.
Cause: `JPypeReferenceQueue.Worker.run` catches `InterruptedException` only.
Control: the same without filling the heap: 0 of 200 objects are kept.
Seen: 3 of 3 runs, 200 of 200 objects kept.
Versions: JPype 1.8.2.dev0 (`cbcc5e94`), CPython 3.12, JDK 25, Linux x86-64.  1.7.1 has the same
code in this thread, but there the script gave no result within 90 seconds after the heap was full.
