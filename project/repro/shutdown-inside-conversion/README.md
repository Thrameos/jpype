# shutdownJVM() in Python code that a conversion calls crashes the process

Run: `python repro.py` with `JAVA_HOME` set.

Wrong: `__index__` of an argument calls `shutdownJVM()`. The process ends with a SIGSEGV. In 1.7.1 it ends with an abort.
Expected: an exception. The call to Java can no longer be made.
Cause: probably that the call in progress goes on with a JVM that is gone. Its `JPJavaFrame` is still open when the JVM is destroyed.
Control: the same argument without the `shutdownJVM()` gives `'1'`.
Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 17 and 25, Linux x86-64.
