# `==` between a Java object and a large int raises

Wrong: `java.lang.Object() == 2**70` raises `OverflowError: int too big to convert`.  So do `!=`,
`2**70 == obj`, `2**70 in [obj]` and `list.index`.  A `java.lang.Object` parameter can take the int,
so the int is converted to compare, and it does not fit a `long`.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: False.  Python's `==` does not raise for two unlike objects.
Control: `obj == 2**63 - 1` is False, and so is `java.awt.Point() == 2**70`.
Also seen: `obj == 1j` raises TypeError, and `obj == chr(0xD800)` raises UnicodeEncodeError.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
