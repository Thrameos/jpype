# A proxy of a class-path interface and a platform interface fails in some processes

The proxy's class loader is taken from the interfaces in an order that comes from a Python `set`,
so it differs between processes. With the platform loader last, the other interface is not visible.

Run: `python repro.py` (`JAVA_HOME` set); 20 processes for each pair.
Expected: the object always works.
Seen: with `java.sql.Driver`, 8 to 11 of 20 processes (4 runs) raise `IllegalArgumentException`
("not visible from class loader: 'platform'").
Control: the same class with `java.lang.Runnable` instead failed 0 times.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
