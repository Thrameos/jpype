# On macOS the java_home fallback returns the Java home folder as bytes, not the library

**Wrong**: when `JAVA_HOME` is not set and the earlier searches find nothing, the output of `/usr/libexec/java_home` is returned as it is: `bytes`, naming the home folder and not `libjli.dylib`.

**Run**: `python repro.py` on any system; the platform is pretended.

**Expected**: the path of the library as a str.

**Seen**: 3 of 3 runs on Linux with the platform pretended; not run on a Mac.  On Linux, `startJVM(jvmpath=b"<java home folder>")` raises `OSError: ... JVM DLL not found`.

**Control**: the same library in a known location is found and returned as a str.

**Cause**: `DarwinJVMFinder._javahome_binary` returns `check_output(...).strip()` (read in the code).  Related: #1905, the macOS version is misread.

**Versions**: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, Linux x86-64 (platform pretended).
