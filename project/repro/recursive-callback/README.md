# Deep recursion through a Java callback ends the process

Run: `python repro.py` with `JAVA_HOME` set.

Wrong: a Python function that Java calls and that calls Java again, such as a visitor, ends the process after about 300 levels on the main thread: "JPype is intentionally crashing now", in `JPJavaError::toPython`. On a thread with a 64 MB stack the same happens when Python's limit of 1000 is reached.
Expected: an exception.
Cured by pull request #2057: `RuntimeError` or `RecursionError`.
Control: the same recursion through `operator.index` gives `RecursionError`.
Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12; master on 3.14.10 free-threaded; JDK 25, Linux x86-64.
