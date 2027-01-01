# A `$` name in `@JImplementationFor` or `@JConversion` never applies

Wrong: `@JImplementationFor("rp.Outer$Inner")` is accepted and never used;
`@JConversion("rp.Outer$Inner", ...)` likewise.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the same as `"rp.Outer.Inner"`: `JClass` takes both spellings, and `$` is the
name `Class.getName()` gives. Or an error.
Seen: 3 of 3 runs.
Control: the dotted name works.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
