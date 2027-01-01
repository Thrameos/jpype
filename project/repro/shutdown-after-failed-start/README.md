# `shutdownJVM()` after a failed start raises `AttributeError`

When an `@onJVMStart` function raises, `startJVM()` passes the error on with the JVM running.
`shutdownJVM()` then raises `AttributeError: module '_jpype' has no attribute 'JPypeContext'`.

Run: `python repro.py` (`JAVA_HOME` set). Control: after a start that works it returns.
Versions seen: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
