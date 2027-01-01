# `str()` of a `byte[]` loses bytes, and `==` with a str compares the lossy text

Bytes that are not UTF-8 are shown as U+FFFD with no error, so two different arrays
equal the same str.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: an error, or the arrays not equal to one str.
Control: a valid array equals its text only.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
