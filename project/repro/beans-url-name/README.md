# jpype.beans names getURL() uRL, where Java beans say URL

Wrong: with `jpype.beans`, `getURL()` becomes the property `uRL`. `java.beans.Introspector` calls it `URL`.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: `URL`.

Seen: `uRL` on `java.net.JarURLConnection`. 3 of 3 runs on master.

Control: the `Introspector` of Java lists `URL`.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
