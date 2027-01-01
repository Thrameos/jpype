# Each read of a package from a class path folder leaves files open

Wrong: each first read of a package from a class path folder leaves a directory stream open.

Run: `python repro.py` with `JAVA_HOME` set (Linux).

Expected: no file stays open, as with a jar.

Seen: open files under the folder grow with each sub-package looked at. 3 of 3 runs on master.

Control: the same classes in a jar leave no file open.

Cause (from reading the code): `JPypePackageManager.collectContents` does not close the stream of `Files.newDirectoryStream`.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
