# numpy.bool_ put into a Java collection

Wrong: it arrives as `java.lang.Double` 1.0 or 0.0, with no error, so
`ArrayList([True]).contains(numpy.bool_(True))` is False.
Run: `python repro.py` with `JAVA_HOME` and numpy present.
Expected: `java.lang.Boolean`, as for Python `bool`.
Seen: `List.add`, `Map.put`, `Object[]`, `contains`, 3 of 3 runs.
Control: the same calls with `True` give Boolean.
`JObject(numpy.bool_(True))` raises TypeError instead.
Versions: JPype 1.8.2.dev0 with numpy 2.6 and 1.7.1 with numpy 2.5,
Python 3.12, JDK 25, Linux.
