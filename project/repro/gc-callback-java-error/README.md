# A Java error inside JPype's garbage collector callback disables Python's collector

Wrong: JPype's `gc.callbacks` entry calls `System.gc()` and has no handler.  If that throws
(here: a Python proxy running deep in a Java recursion, little stack left), the C++ exception
unwinds through CPython's collector, which stays marked as running.  From then on
`gc.collect()` returns 0 and no cycle is ever freed.  No error is reported.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: the cycle is freed after the call.
Cause: `PyJPModule_collect` and `JPGarbageCollection::onEnd` let the exception out
(seen with gdb: `JPJavaFrame::check` throws under `onEnd`).
Control: the same with JPype's callback removed from `gc.callbacks`.
Versions: JPype 1.8.2.dev0, CPython 3.12, JDK 25, Linux x86-64.  1.7.1 has the same unguarded
call, but this script did not make it fail there.  Reading only: with no JPype call above the
callback, the same exception would end the process.
