# Buffer view of a rectangular Java array over 2 GiB crashes

`memoryview` or `numpy.asarray` of a 2100 x 1 MiB `byte[][]` kills the process (SIGSEGV in libc, then abort).
A probable cause is the 32-bit byte offset used while the rows are copied.
Also, in 1.8 only: `bytes` of 4 GiB + 10 passed as a `byte[]` argument arrives as 10 bytes, no error.

Run: `python repro.py` (`JAVA_HOME` set, about 3.6 GB of memory available).
Expected: right data or a Python exception; for the bytes, an exception.
Seen: crash for both kinds of view, 3 of 3 runs; bytes shortened to 10, 3 of 3 runs.
`JArray(JByte)(data)` with the same bytes raises `ValueError`, as it should.
Control: the same view at 2040 x 1 MiB gives the right data; 10 bytes arrive as 10.
Versions: CPython 3.12, JDK 25, Linux x86-64. JPype 1.8.2.dev0 does both; 1.7.1 crashes on the view
and refuses the long bytes with `ValueError`.
