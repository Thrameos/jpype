# shutdownJVM(): a Java exception raised in another thread arrives as RuntimeError

Wrong: a Java exception raised in another thread during `shutdownJVM()` arrives as a plain `RuntimeError` with the Java text. `except JException` and `except JVMNotRunning` both miss it.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the Java exception or `JVMNotRunning`.

Seen: some calls raise `RuntimeError`. In 2 runs of the script on master, each with 3 of 3 processes.

Control: before the shutdown the same call raises `java.lang.NumberFormatException`.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64. In one run on master the process did not end (#1766); the script does not count such a run.
