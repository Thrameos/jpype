# dir(package) stays out of date if it is read while another thread adds a jar

**Wrong**: while one thread adds a jar to the class path, another calls `dir()` on a package that the jar adds to. After the add has finished, `dir()` still gives the old list, and does so until another jar is added. The new classes can be used; only the list is wrong.

**Run**: `python repro.py` with `JAVA_HOME` set.

**Expected**: the list with the classes of both jars once `addClassPath()` has returned.

**Seen**: 3 of 3 runs, 8 of 8 rounds in each. The added jar has no directory entries and 6000 directories, so that its scan takes long enough to meet.

**Control**: the same adds without a `dir()` during them: 0 of 8.

**Cause**: `JPypeClassLoader.addURL` changes the cache `code` first, then adds the URL and scans the jar for its missing directories. `JPypePackage.checkCache` reads the new code, loads the old contents and keeps them as current. Changing `code` after the scan would close this. The constructor of `JPypePackage` also reads the code after the contents (read in the code, not run).

**Versions**: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
