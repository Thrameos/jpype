# A str with an unpaired surrogate cannot become a Java String

A Java String and a Python str can both hold one half of a surrogate pair.  Passing such a str to
Java raises `UnicodeEncodeError`, and `str()` of such a Java String raises too, so the text cannot
make the trip in either direction.  It fails loudly.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: the same UTF-16 units on the other side.
Control: a whole pair works.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
