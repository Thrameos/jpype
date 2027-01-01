# On Windows the registry search misses the JavaSoft\JDK key of JDK 11 and later

**Wrong**: the registry is searched under `JavaSoft\Java Runtime Environment` and `JavaSoft\JRE` only.  A JDK registered under `JavaSoft\JDK` is not found when `JAVA_HOME` is not set.

**Run**: `python repro.py` on any system; the platform is pretended.

**Expected**: the JDK is found.

**Seen**: 3 of 3 runs on Linux with a pretended `winreg`; not run on Windows, so the values a real installer writes under the key were not checked.

**Control**: the same values under the `JRE` key are found.

**Cause**: `WindowsJVMFinder.reg_keys` lists the two JRE keys (read in the code).

**Versions**: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, Linux x86-64 (platform pretended).
