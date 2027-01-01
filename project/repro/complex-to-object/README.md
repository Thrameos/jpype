# A numpy complex number loses its imaginary part

Wrong: `numpy.complex64`, `complex128` and `clongdouble` given where Java takes an
`Object` (or a `double`) arrive as the real part. Only numpy's `ComplexWarning` shows it.
Run: `python repro.py` with `JAVA_HOME` set and numpy present.
Expected: `TypeError`, as for a Python `complex`.
Seen: `java.lang.Double` 3.0 for 3+4j.
Control: a Python `complex` raises `TypeError`.
`float()` of a numpy complex does the same in plain Python, with the same warning.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, numpy 2.6, JDK 25, Linux.
