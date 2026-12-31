# An interface overload of a java.lang.Object method

Wrong: on an object seen as the interface (anonymous class, or `JObject(x, I)`),
`toString(int)` and `hashCode(int)` raise TypeError, and `equals("s")` silently
runs `Object.equals` (False) in place of `I.equals(String)` (True).
Run: `python repro.py` with `JAVA_HOME` set.
Expected: every overload can be called and the closest one runs.
Seen: 3 of 3 runs.  On an object of a public class all three work.
Control: `name(int)` and `toString()` on the same objects work.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
1.7.1 also fails `hashCode(int)` and `equals("s")` on the public class.
