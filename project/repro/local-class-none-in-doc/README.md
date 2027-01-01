# The docstring names a local class `None`

A method that returns a local or anonymous class is documented as returning `None`:
`getCanonicalName()` is null for such a class.  Only the text is wrong.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: the class's name.
Control: a method returning a named class.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
