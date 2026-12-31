# isinstance changes its answer after shutdownJVM

Wrong: for objects made before the shutdown, `isinstance(e, jpype.JException)`
and `isinstance(x, java.util.List)` (also `Collection`, `Comparable`) turn from
True to False. `issubclass` does the same.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the same answer as before.
Seen: 8 interface checks and 2 `JException` checks change, 3 of 3 runs. 1.7.1
also aborts the process on `jpype.JException` and `jpype.JInterface` checks.
Control: `isinstance(e, java.lang.Exception)` and
`isinstance(ArrayList(), java.util.ArrayList)` stay True.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
