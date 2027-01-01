# An empty class path entry is dropped from a list and from `-Djava.class.path`

`java` reads an empty entry as the current directory. `startJVM` removes empty entries, so
classes in the current directory are not found.

Run: `python repro.py` (`JAVA_HOME` set).
Expected: `found`, as `java -cp 'find.jar:'` does. Controls: the same text as `classpath=`
one string, or in `CLASSPATH`, keeps the current directory.
Versions seen: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
