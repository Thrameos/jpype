# A Java exception raised during `shutdownJVM()` arrives as `RuntimeError`

Threads call `Integer.parseInt("x")` while the main thread shuts the JVM down. Some calls raise
a plain `RuntimeError` holding the Java text, which neither `except jpype.JException` nor
`except jpype.JVMNotRunning` catches.

Run: `python repro.py` (`JAVA_HOME` set).
Control: before the shutdown the same call raises `java.lang.NumberFormatException`.
Versions seen: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
