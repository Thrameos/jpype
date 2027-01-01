# Passing a function to Java fails by chance while another thread loads classes

Wrong: a call with a Python function for a functional interface raises `NullPointerException`
("functional_interface_parameter_count") by chance while new Java classes are being wrapped.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: every call works.
Cause: `TypeManager.interfaceParameterCount` reads the `HashMap` `classMap` without the
monitor that its writers hold.
Seen: 3 of 3 runs on 3.14t with the GIL off, from Python alone.  With the GIL, 3 of 3 runs
only with a Java thread as the reader (the second part, which calls the method itself).
#1854 makes the map concurrent; it does not mention this.
Control: the calls made before the loading starts.
Versions: JPype 1.8.2.dev0 and 1.7.1 (Java part), CPython 3.12 and 3.14t, JDK 25, Linux x86-64.
