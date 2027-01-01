# shutdownJVM() in a callback on the main thread aborts or hangs

Run: `python repro.py` with `JAVA_HOME` set.

Wrong: the main thread calls Java, Java calls a Python proxy, and the proxy calls `shutdownJVM()`. On JDK 17 the process aborts with `double free or corruption`. On JDK 25 it hangs.
Expected: an exception from `shutdownJVM()` in the callback, as there is for a callback on another thread, or a clean end.
Cause: Java is still running on this thread, so it can not leave the JVM. On JDK 25, `abandonThreadAfterShutdown()` in `jp_proxy.cpp` then ends the main thread.
Control: the same callback without the `shutdownJVM()` returns.
Versions: JPype master (`cbcc5e94`), CPython 3.12, JDK 17 and 25, Linux x86-64. JPype 1.7.1 aborts on JDK 17 too, but does not hang on JDK 25: the call returns there.
