# `__doc__` from javadoc

Wrong: javadoc is dropped or garbled for: `<kbd>`, an empty code block, a nested class,
many `<br/>`, a parent read first; link words are lost; a lone `@param` gets the
wrong type. The HTML parser loses or rejects some markup.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: the text of the comment.
Seen: 16 of 16 parts, 3 of 3 runs. 1.7.1: `@param` not shown (no method javadoc there).
Control: one well formed comment or markup next to each.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
