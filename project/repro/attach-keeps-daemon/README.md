# The guide says Thread.attach() converts a daemon thread to a user thread; it does not

Run: `python repro.py` with `JAVA_HOME` set.

Wrong: a thread that is attached as a daemon stays one after `java.lang.Thread.attach()`.
Expected by the guide (`userguide.rst`, "Customized Methods"): a user thread.  The docstring of `attachAsDaemon` says
the thread must be detached first.
Control: after `detach()` then `attach()` it is a user thread.
Versions: master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.  A fault of the guide.
