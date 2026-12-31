# A class loader's lock and JPype's class lookup can deadlock

**Claim.** A class whose class loader takes a lock can hang JPype for ever when
another thread holds that lock and calls into Python.

## Run
    javac -d classes demo/*.java
    python repro.py python     # hangs; prints a thread dump after 8 s
    python repro.py java       # control
    python repro.py inside     # second form
JDK 11 or later, Linux. For a free-threaded Python set `PYTHON_GIL=0`.

`demo.NotifyingLoader` is a `URLClassLoader` that is not parallel capable, so
Java holds the loader's monitor for the whole of `loadClass`. While it loads
`demo.Other` on a Java thread it calls a `Runnable`. The main thread asks for the
wrapper of `demo.User`, whose methods name `demo.Param`, a class of the same
loader. The loader waits until the main thread is blocked before it calls the
listener, so the order is fixed.

## Expected
Both loads finish and the script prints `DONE`, then `RESULT OK`.

## Seen
| build | `python` | `inside` | `java` (control) |
|---|---|---|---|
| 1.8.2.dev0, Python 3.12 | 12 of 12 hang | 12 of 12 hang | 0 of 12 |
| 1.8.2.dev0, Python 3.14t, GIL off | 12 of 12 hang | 0 of 12 | 0 of 12 |
| 1.8.2.dev0, Python 3.14t, GIL on | 12 of 12 hang | 12 of 12 hang | 0 of 12 |
| 1.7.1, Python 3.12 | 12 of 12 hang | 12 of 12 hang | 0 of 12 |

`python` form: the JVM reports the deadlock itself.

    "main": waiting to lock a demo.NotifyingLoader, held by "loads-Other"
        at java.lang.Class.getDeclaredMethods0
        at java.lang.Class.getMethods
        at org.jpype.manager.TypeManager.createOrdinaryClass
        at org.jpype.manager.TypeManager.findClass
        - locked a org.jpype.manager.TypeManager
    "loads-Other": waiting to lock a org.jpype.manager.TypeManager, held by "main"
        at org.jpype.proxy.JPypeProxy.invoke
        at demo.NotifyingLoader.findClass
        at java.lang.ClassLoader.loadClass
        - locked a demo.NotifyingLoader

`inside` form: the Python listener has already started when the lookup begins.
"main" is blocked as above, but "loads-Other" is in `JPypeProxy.hostInvoke`
(native) and waits for no Java lock. The lookup calls Java without releasing the
GIL, so the listener cannot get the GIL back. The JVM reports no deadlock. With
the GIL off this form finishes.

## Control
`java`: the listener is written in Java; nothing else differs. It finishes.
