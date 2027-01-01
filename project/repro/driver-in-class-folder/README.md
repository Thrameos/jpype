# A JDBC driver in a class folder added after start is not found

Wrong: `addClassPath(folder)` after the JVM started, whether or not `DriverManager` was used; the folder
names its driver in `META-INF/services/java.sql.Driver`; `getConnection` says "No suitable driver".
Run: `python repro.py` (`JAVA_HOME` set).
Expected: a connection, as the docstring of `addClassPath` says and as the same files in a jar give.
Seen: as described, 3 of 3 runs. `JClass` on the driver class makes it work.
Control: the same folder as a jar, added before or after the first use; the folder at start.
Versions: JPype 1.8.2.dev0, Python 3.12, JDK 25, Linux. On 1.7.1 the jar fails too.
