# A @JImplements class that holds its own instance is never collected

Wrong: after `C.inst = C()` on a `@JImplements` class, `gc.collect()` does not
free the class or the instance once the outside references are gone.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: both collected, as for a plain class.
Seen: 50 of 50 classes and instances stay, with `deferred` False and True,
3 of 3 runs.
Control: a plain class that holds its instance, and a `@JImplements` class that
does not, are all collected. 1.7.1 keeps even that class (not its instances).
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
