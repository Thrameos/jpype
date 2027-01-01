# The memory size used by the garbage collection policy wraps past 2 GiB

On glibc with the GIL, JPype reads the heap size from `mallinfo()`, which counts in `int`.  Past
2 GiB the size is negative, and the code that decides when to call Java's garbage collector compares
nonsense.  What that does to a run was not measured.  Objects under 512 bytes and blocks mapped one
by one (large numpy arrays) are not counted, so it takes much memory in blocks of middle size.

Run: `python repro.py` with `JAVA_HOME` set.  It asks for 2.3 GiB and touches little of it.
Expected: a size above 2 GiB.  (`mallinfo2` counts in `size_t`.)
Control: the size is positive before.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
