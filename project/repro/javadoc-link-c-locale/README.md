# In the C locale a class with a non-ASCII name loses its javadoc links

Run: `python repro.py` with `JAVA_HOME` set (the script sets `LC_ALL=C` itself).

Wrong: `JavadocTransformer.toReference` returns null for `#f` in such a class, so the link is dropped from the docstring.
Expected: `:meth:`~Name.f``.
Cause: `Paths.get(ws.cls.getName()...)` raises `InvalidPathException`, which the method catches.
Control: the class `Plain`.
Versions: master (`cbcc5e94`), 3 of 3, CPython 3.12, JDK 25, Linux x86-64.
Weak: text of a docstring only.
