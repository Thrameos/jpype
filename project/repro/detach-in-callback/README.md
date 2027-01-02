# Thread.detach() inside a callback does nothing and then shutdownJVM() hangs

Run: `python repro.py` with `JAVA_HOME` set (about 25 seconds).

Wrong: `java.lang.Thread.detach()` called in a proxy method leaves the thread attached, reports nothing, and removes
the automatic detach at thread end.  A thread that had called `Thread.attach()` then keeps `shutdownJVM()` waiting for ever.
Expected: an error, or the thread is detached when it ends.  The guide says `detach()` "cannot fail".
Cause: `JPContext::detachCurrentThread` ignores the `JNI_ERR` of `DetachCurrentThread` and calls `unregisterAutoDetach()`.
Control: without the `detach()` call the shutdown returns.
Versions: master (`cbcc5e94`), 3 of 3 hang, control 3 of 3 clean; CPython 3.12, JDK 25, Linux.  1.7.1 hangs with and
without the call (it has no automatic detach), so it says nothing there.
