# __doc__: a javadoc comment with an empty code block is lost

Wrong: a comment with `<pre><code></code></pre>` gives no documentation from javadoc.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the text of the comment.

Seen: the plain listing. 3 of 3 runs on master.

Control: the same with a line in the block.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
