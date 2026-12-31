# @JImplements of java.util.Comparator requires equals

`Comparator` declares `equals(Object)` as abstract, but every Java object already has it.
The override check does not allow for that.

Run: `python repro.py` (`JAVA_HOME` set).
Expected: a class with `compare` only is accepted, as a Java lambda is.
Seen: `NotImplementedError: ... requires method 'equals' to be implemented`, 3 of 3 runs.
Control: the same class with `equals` added sorts a list.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
