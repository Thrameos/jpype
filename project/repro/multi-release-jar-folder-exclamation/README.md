# A multi-release jar in a folder with ! shows only its versioned classes in dir()

Wrong: for a multi-release jar that has a directory entry under `META-INF/versions/N/`, in a folder with `!` in its path, the classes that only the base part has are left out of `dir(package)`.

Run: `python repro.py` with `JAVA_HOME` naming a JDK 11, 17 or 21. JDK 25 does not reach the code.

Expected: the same names as for the jar in a folder named `plain`.

Seen: `['A']` in place of `['A', 'B']`. 3 of 3 runs on master.

Control: the same jar in `plain`, and `JClass` of the missing class.

Cause (from reading the code): `JPypePackageManager.getJarContents` cuts the URL at the first `!`, which is then the one of the folder name, so the base part is not collected.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 17, Linux x86-64.
