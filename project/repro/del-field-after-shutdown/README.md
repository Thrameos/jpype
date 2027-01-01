# `del obj.field` after `shutdownJVM()` reads freed memory

Wrong: `del o.field` after `shutdownJVM()` raises `AttributeError: Java field 'g' can't be deleted`, reading the
field's record after it was freed; with freed memory overwritten (`MALLOC_PERTURB_`) it is a SIGSEGV.
Run: `python repro.py` with `JAVA_HOME` set.  glibc only.
Expected: `JVMNotRunning`, as for `o.field = 1` (1.7.1 does this).
Seen: 3 of 3 runs.
Control: the assignment.
Versions: JPype master (cbcc5e94), CPython 3.12, JDK 25, Linux x86-64.
