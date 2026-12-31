# Packages and class path entries

Wrong: (a) a jar with directory entries for only some folders: sub-packages are not found.
(b) a class path folder with `%` in its name: `dir` is empty or raises.
(c) each read of a package from a folder leaves files open. (d) a class from a jar
added after the start has no code source.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: as for a complete jar, a plain folder name, a jar, and a jar given at start.
Seen: all four, 3 of 3 runs. (c) 200 files open after 100 re-reads, none for repeated `dir`.
Control: a jar with all or no directory entries works; a jar leaves no file open.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
