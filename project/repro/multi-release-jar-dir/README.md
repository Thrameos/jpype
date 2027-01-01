# A multi-release jar in a folder with a space: `dir` of its packages is empty

Wrong, on JDK 11 to 21, for a multi-release jar that has a directory entry under
`META-INF/versions/N/`:

* In a folder with a space, `(`, or `%` in its path, `dir(package)` and `from package import *`
  give nothing, also for the classes of other jars of that package that come later.
* In a folder with `!`, the classes that only the base part has are left out.
* In a folder with `#` or `[`, `dir(package)` raises `IllegalArgumentException`.

Run: `python repro.py` with `JAVA_HOME` set to a JDK 11, 17 or 21.  JDK 25 gives the plain
directory URL for such a package, so the code is not reached there (NOT REPRODUCED).
Expected: the same names as for the jar in a folder named `plain`.
Seen: 3 of 3 folders with JDK 17; the space case with 11 and 21 too.
Cause: `JPypePackageManager.getJarContents` takes the decoded text of the URL, cuts it at the
first `!` and builds a new URI from the pieces.
Control: the same jar in `plain`; a jar that is not multi-release in the same folder.
Versions: JPype master and 1.7.1, CPython 3.12, Linux x86-64.
