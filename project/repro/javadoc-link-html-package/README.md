# A javadoc link to a class in a package named `html` loses the package

Wrong: `{@link rp.html.Foo}` shows in `__doc__` as `rp.Foo`. The pattern `".html"` in
`JavadocTransformer.toReference` is a regular expression and matches the package too.
Run: `python repro.py` with `JAVA_HOME` set.
Expected: `rp.html.Foo`.
Seen: 3 of 3 runs.
Control: a link to `rp.web.Bar` keeps its package.
Versions: JPype 1.8.2.dev0 and 1.7.1, Python 3.12, JDK 25, Linux.
