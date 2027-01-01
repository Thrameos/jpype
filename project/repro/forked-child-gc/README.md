# Garbage collection in a forked child hangs, also if the child does not use Java

Run: `python repro.py` with `JAVA_HOME` set (Linux, about 20 s).

Wrong: a program that uses JPype forks. `gc.collect()` in the child never returns, although the child does not use Java.
Expected: the collection ends. The guide says that a forked child can not use JPype, but not that it can not use Python.
Cause: JPype's callback in `gc.callbacks` calls `System.gc()` once the memory grew enough. The child has no VM thread, so it waits for ever in `VMThread::wait_until_executed`.
Control: the same with `gc.callbacks.clear()` in the child.
Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12; master on 3.14.10 free-threaded; JDK 17 and 25, Linux x86-64.
