# A javadoc list nested eleven deep loses its indentation

`JavadocRenderer.indentation` returns no spaces at all past 40 columns, so the deepest items of the
list appear at the left margin in `__doc__`.  Real javadoc is unlikely to nest so far.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: the indentation keeps growing, or stops at its largest.
Control: the ten outer levels are indented.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
