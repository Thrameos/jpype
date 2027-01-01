# HTML parser: an empty CDATA section makes the parse fail

Wrong: `<![CDATA[]]>` is refused. This is `org.jpype.html`, which reads the javadoc pages.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the same result as for `<x>a<![CDATA[z]]>b</x>`.

Seen: `NoSuchElementException`. 3 of 3 runs on master.

Control: `<x>a<![CDATA[z]]>b</x>`.

Cause (from reading the code): `EndCData` takes the first entry of a stack that is then empty.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
