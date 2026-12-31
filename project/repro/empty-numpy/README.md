# An empty `numpy.py` on the path stops `import jpype`

Wrong: when `import numpy` gives a module without the numpy types, `import jpype`
fails with `SystemError: initialization of _jpype raised unreported exception`.
The cause names `numpy.int32`; the message itself does not mention numpy.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: JPype imports as it does without numpy, or names numpy.
Seen: with an empty `numpy.py`, 3 of 3 runs. With an empty folder `numpy`, it imports.
Control: a `numpy.py` that raises `ImportError` is ignored and JPype works.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
