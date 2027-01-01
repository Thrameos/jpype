# dir() and import * are empty for a multi-release jar in a folder with a space (JDK 11 to 21)

Wrong: for a multi-release jar that has a directory entry under `META-INF/versions/N/`, in a folder with a space in its path, `dir(package)` gives nothing; in a folder with `#` it raises `IllegalArgumentException`. The old script also saw `(`, `%` and `[`. A folder with `!` is another fault, split off.

Run: `python repro.py` with `JAVA_HOME` naming a JDK 11, 17 or 21. JDK 25 does not reach the code.

Expected: the same names as for the jar in a folder named `plain`.

Seen: nothing for a space; `IllegalArgumentException` for `#`. 3 of 3 runs on master.

Control: the same jar in `plain`, and `JClass` of a class of the jar.

Cause (from reading the code): `JPypePackageManager.getJarContents` takes the decoded text of the URL and builds a new URI from the pieces.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 17, Linux x86-64.
