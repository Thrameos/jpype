# `import` fails by chance while another thread calls `addClassPath`

Wrong: while one thread adds jars that have no directory entries, another thread can be told
that a package which was added long before does not exist (`ModuleNotFoundError`), and a
direct resource lookup raises `IndexOutOfBoundsException` or `NullPointerException`.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: every import of the old package works.
Seen: 3 of 3 runs; 58 to 101 of about 2000 imports failed in two runs.
Cause: `JPypeClassLoader.map` is a plain `HashMap`.  `addResource` writes it (and puts an
empty list before it adds the URL) while `findResource` and `findResources` read it without
a lock.
Control: the added jars have directory entries, so the map is not written: no failures.
Versions: JPype master and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
