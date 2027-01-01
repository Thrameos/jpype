# A class path wildcard finds other jars than `java` does

The entry is handed to `glob` with `.jar` appended, so `lib/*` misses `x.JAR` (and, with
`classpath=`, hidden jars, which `addClassPath` takes), and any entry ending in `*` is a
pattern: `x[1]*` matches `x1.jar` and not `x[1]a.jar`.

Run: `python repro.py` (`JAVA_HOME` set; Linux or macOS).
Expected: the jars `java -cp lib/*` finds. Control: a lower case visible jar is found.
Versions seen: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
