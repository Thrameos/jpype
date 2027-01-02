# Recursion through the __index__ of an argument ends the process

Run: `python repro.py` with `JAVA_HOME` set.

Wrong: an `__index__` that calls Java with the same object again ends in a segmentation fault after about 750 to 900 levels.
Expected: `RecursionError`, as Python gives for the same through a function written in C (the control, `operator.index`).
Cases: an argument of a method, `JInt(x)`, an item of an `int[]`. In 1.7.1 `JInt(x)` raises `SystemError` and does not crash.
Cause (a guess from the numbers, not traced): each level uses about 10 KB of the 8 MB stack, so the stack ends before Python's limit of 1000 is reached, and JPype does not check for it.
Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12; master on 3.14.10 free-threaded; JDK 25, Linux x86-64.
