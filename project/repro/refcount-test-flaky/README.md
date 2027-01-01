# testIndexKeepsReference fails by chance

`test_jclass.py` compares `sys.getrefcount(java.lang.String)` before and after 300 index
operations without collecting first.  Garbage left by an earlier test that holds the class,
collected meanwhile, lowers the count: "17 != 18".

Run: `python repro.py` with `JAVA_HOME` set.
Expected: the count is unchanged.
Control: the same without the garbage.
This shows the mechanism with planted garbage; which test leaves it was not found.
