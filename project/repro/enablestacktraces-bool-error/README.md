# Private: _jpype.enableStacktraces() with a failing __bool__ gives SystemError

Wrong: the result of `PyObject_IsTrue` is not checked, so the call returns a value with an error set.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the error of `__bool__`.

Seen: `SystemError`. 3 of 3 runs on master.

Control: `enableStacktraces(False)` returns.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
