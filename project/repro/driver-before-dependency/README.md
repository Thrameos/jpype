# A JDBC driver added before its dependency stays unusable

After the JVM starts, `addClassPath` of a driver jar initializes the driver class at once. If its
static initializer needs a jar not yet added, the error is swallowed and the class stays failed.

Run: `python repro.py` (`JAVA_HOME` set).
Expected: after both jars are added, `DriverManager.getConnection` works.
Seen, 3 of 3 runs: "No suitable driver"; loading the class raises `NoClassDefFoundError`.
If the dependency is only the driver's superclass, `getConnection` also fails until the driver
class is loaded by hand, then works.
Control: dependency added first, or both on the class path at start, works.
Versions: JPype 1.8.2.dev0, CPython 3.12, JDK 25, Linux x86-64. In 1.7.1 addClassPath registers
no driver at all, and loading the class by hand works.
