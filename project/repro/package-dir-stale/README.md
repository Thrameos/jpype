# dir() of a Java package can miss a class path that was added while the package was read

Run: `python repro.py` with `JAVA_HOME` set.

Wrong: if `addClassPath()` runs in another thread while JPype reads the contents of a package for the first time, `dir()` of that package never shows what was added.
Expected: it shows it, as for a class path added later.
Effect: `dir()` and completion only. `package.name` looks the name up itself and finds it.
Cause: the constructor of `JPypePackage` reads the contents first and the version of the class path after that, so the old contents carry the new version.
Control: the same folder added before the package is read.
Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64. The script forces the order of the two threads with a class loader that waits.
