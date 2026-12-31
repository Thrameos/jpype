# A customizer that raises, on a Java exception class

Wrong: when Java throws an exception whose `__jclass_init__` raises, JPype
stops the whole process ("internal error it cannot safely recover from"),
also after an earlier `JClass` lookup already reported the error.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the Java exception, or the customizer's error, and a live process.
Seen: throw, lookup-then-throw and Java-to-Python callback, 3 of 3 runs.
Control: a customizer that does not raise gives the Java exception.
Also: as the cause of another exception, the cause chain is silently dropped.
Versions: JPype 1.8.2.dev0 with JDK 25, Python 3.12, Linux.
1.7.1 survives: the first throw gives `RuntimeError: Fatal error occurred`
(in a callback Java gets `PyExceptionProxy: null`), later throws are normal.
