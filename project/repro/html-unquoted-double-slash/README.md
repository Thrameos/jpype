# HTML parser: // in an unquoted attribute value loses a slash

Wrong: one of two slashes of an unquoted value is lost. This is `org.jpype.html`, which reads the javadoc pages.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the same result as for `<x><a href="a//b">t</a></x>`.

Seen: `href='a/b'`. 3 of 3 runs on master.

Control: `<x><a href="a//b">t</a></x>`.

Cause (from reading the code): the `Cleanup` rule for `/` in `HtmlGrammar` drops a slash when another token follows.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
