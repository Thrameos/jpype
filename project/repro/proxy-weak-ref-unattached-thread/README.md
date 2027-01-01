# A proxy freed on a thread that has not used Java leaves its JNI weak reference behind

**Wrong**: when the last reference to a Python proxy goes away on a thread that is not attached to Java, JPype does not delete the JNI weak global reference it made for the proxy. Each such proxy costs the JVM one handle until the process ends. Python's garbage collector can run on any thread. #1959, which repairs the same for strong references (#1891), says that it does not change this one.

**Run**: `python repro.py` with `JAVA_HOME` set.

**Expected**: the count of weak references comes back down, as when the main thread drops the proxies, and as in 1.7.1.

**Seen**: 3 of 3 runs. `jcmd Thread.print` counts 0, 2000, 4000, 6000 weak references over three rounds of 2000 proxies.

**Control**: the same proxies dropped on the main thread leave 0.

**Cause**: `JPContext::ReleaseWeakGlobalRef` deletes only when `GetEnv` returns `JNI_OK` (`native/common/jp_context.cpp`). The handle does not keep the Java object alive.

**Versions**: JPype 1.8.2.dev0, a regression: 1.7.1 stays at 0. CPython 3.12, JDK 25, Linux x86-64.
