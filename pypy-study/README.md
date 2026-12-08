# PyPy study (2026-12-07)

Target: PyPy 3.11.15 (PyPy 7.3.23), JDK 17, JPype master 95ba5d3c plus #1737
(fix/jmethod-own-type, which removes the FunctionType base of `_JMethod`). Setup: `uv python
install pypy3.11`, a venv, `pip install -e .`, then copy `native/_jpype.so` to
`site-packages/_jpype.pypy311-pp73-x86_64-linux-gnu.so` (portability item 2).

The commits on this branch after the merge of #1737 are every change made to get the suite
running (native/ and jpype/). All native changes sit under `#if defined(PYPY_VERSION)` and
the Python changes test `sys.implementation.name`, so the CPython path is unchanged. They
are study workarounds, not proposed fixes.

`results.tsv` is the final per-file run: test file, exit code, pytest summary line.

## Result

Per-file pytest run (`-p no:randomly`, each file in its own process):

| Run | files pass | files fail | files abort | passed | failed+errors |
|---|---|---|---|---|---|
| First run that started the JVM | 43 | 12 | 46 | 457 | 537 |
| After builtin-slot fixes (5-8) | 45 | 44 | 12 | 920 | 686 |
| Final | 83 | 17 | 1 | 1713 | 33 |

(The big drop in errors between runs 2 and 3 is also the SQL test jars being copied into
`lib/`; that was a setup omission, not a PyPy issue.)

## Findings

Each has a standalone reproduction (no JPype) unless marked otherwise. `c-api-probes/*.c`
build with `gcc -shared -fPIC -I<pypy include> X.c -o X.pypy311-pp73-x86_64-linux-gnu.so`
(and `$(python3.12-config --includes)` / `--extension-suffix` for CPython), then run the
matching `run_*.py` under both interpreters. Paths below are relative to this directory.

### PyPy bugs or deviations (candidates to report upstream to PyPy)

4. **Crash: C slot/method of a metatype called on a class still being created.** A C `mro`
   method crashes in `type_attach` (create_ref of the half-built type); so does a Python
   mro plus a C `tp_getattro` (via `validate_custom_mro`). `metatype-mro/meta_mro.c`,
   `meta_getattro.c`, `run.py`, `run2.py`. Workaround: mro and `__getattribute__` in Python.
5. **C3 enforced even with a custom mro.** PyPy rejects bases that are not C3-consistent
   ("cycle among base classes") even when the metaclass defines `mro()`. CPython does not
   check. `pure-python/custom_mro2.py`. Java allows hierarchies with no C3 order at all:
   `jpype.mro.MultipleInterfaces implements ICombined1, ICombined2` with
   `ICombined1 extends IA, IB` / `ICombined2 extends IB, IA` cannot be represented on PyPy
   by any base order. That is the one remaining aborting file (test_mro), and the abort
   after the TypeError is finding 4 again (finalizer on the half-built class).
   Workaround for everything else: superclass first, then drop any base another base
   already derives from (`jpype/_jclass.py` `_jclassPre`, PyPy only).
8. **Builtin slots that are NULL or re-dispatch.** NULL on PyPy: `PyType_Type.tp_traverse`,
   `tp_clear`, `PyLong_Type`/`PyFloat_Type`/`PyUnicode_Type.tp_richcompare`
   (`c-api-probes/slots.c`). The non-NULL ones (`PyBaseObject_Type.tp_getattro`, int/float
   `tp_repr`/`tp_str`/`tp_hash`, `nb_int` ...) dispatch through `type(self)` again and land
   back in the subclass override, so calling `PyLong_Type.tp_repr(self)` from a JPype
   override recurses (`getattro_probe.c`). Workaround: call the base method by name
   (`int.__repr__(self)`) on PyPy (`PYJP_BASE_*` macros in pyjp.h).
9. **`int.__int__(self)` / `int.__index__(self)` re-dispatch to the subclass override**
   (RecursionError); `float.__float__`/`float.__int__` do not. `pure-python/int_subclass.py`.
   Workaround: `int.__add__(self, 0)`.
10. **`PyUnicode_Concat(str_subclass, str)` dispatches to the subclass's `nb_add`.**
    `c-api-probes/capi2.c` + `run_capi2.py`. Hit by `JChar("x") + "test"`.
    Workaround: `str.__add__`.
11. **`PySequence_Check` is false for a Python subclass of a C heap type that only has
    `mp_subscript`, even when the subclass defines `__getitem__` in Python.** CPython says
    true for the latter. `c-api-probes/seqcheck.c` + `run_seqcheck{,2,3}.py`. Hit by
    `a[1:3] = b[1:4]` and `JArray(JDouble)(other_array)` ("can only assign a sequence").
12. **Buffer shape taken from an overridden `__len__`.** For `class q(bytes): __len__ ->
    5` around 3 bytes, PyPy's `PyObject_GetBuffer` reports `shape[0] == 5`; CPython reports
    3. JPype trusts the shape, so `JArray(JInt)(5)[:] = q(...)` reads 2 bytes past the
    buffer and stores them (zeros in practice) instead of raising "mismatched size".
    `c-api-probes/capi3.c` + `run_capi3.py`. 7 primitive-array test failures. Not patched.
13. **`PyErr_CheckSignals()` does not deliver a signal requested by
    `_thread.interrupt_main()`;** it is raised later at a bytecode boundary.
    `c-api-probes/checksig.c` + `run_checksig.py`. JPype's SIGINT design relies on it:
    the signal is recorded, then the main thread is `Thread.interrupt()`ed, and
    `JPJavaError::toPython` returns early on `PyErr_CheckSignals()`. On PyPy the check
    passes, the conversion makes Java calls with the interrupt flag set, one throws
    `InterruptedException: sleep interrupted` (JPypeContext.clearInterrupt), and the
    `catch(...)` in `JPJavaError::toPython` fail-fasts the process.
    `signal-stress/stress.py 10` aborts every run on PyPy. Same harness on CPython 3.12
    (master build): 3 runs of 10 s, ~140k conversions and ~35k interrupts each, no failure.
    Not patched. Both test_signals failures.
14. **`pickle.Unpickler` subclass calling `pickle.Unpickler.__init__` fails**
    (`_pickle.Unpickler` has only `__new__`). `pure-python/unpickler_subclass.py`.
    All test_pickle failures (`jpype.pickle.JUnpickler`). Not patched.
15. `PyObject_GetBuffer(bytes, PyBUF_WRITABLE)` raises ValueError, not BufferError
    (test_fault, one assertion).

### JPype portability (code that assumes CPython)

1. **Compile: direct struct access** - `func_code`, `im_func`, PyLong digits,
   `PyBaseExceptionObject::args`, `PyErr_SetInterruptEx`. Public API in the patch.
   (My first `args` replacement read `self.args`, which is a Python property over `_args`,
   and recursed; the patch reads `BaseException.args` through its descriptor.)
2. **Extension filename has no SOABI.** native/CMakeLists.txt uses
   `Python3_add_library(_jpype MODULE ...)` without `WITH_SOABI` and forces
   `SUFFIX ".so"`; PyPy only imports the tagged name. Worked around by copying.
3. **Direct slot calls / identity sentinels.** `PyJPClass_Type->tp_call` is NULL; sentinel
   kwargs dicts compared by identity are copied by PyPy. `Py_TYPE(self)->tp_new` on a
   runtime-created array class is NULL too (array slicing). All replaced by calls through
   the object protocol on PyPy.
6. **`gc.callbacks` does not exist** (PyPy has `gc.hooks`). JPype's GC linkage is skipped
   on PyPy in the patch, so Java/Python GC coordination is off there.
7. #1737 removed the "function is not an acceptable base type" blocker (`_JMethod`).

### Test-suite assumptions (not JPype bugs)

- `sys.getrefcount`, `gc.is_tracked`, `gc.callbacks`, `__sizeof__` missing: test_proxy,
  test_thread, test_typerefs, test_gc_reflection, test_gcfree_leaves.
- Deferred finalization (no refcounting): test_leak2 (4, Tracer counts 100 live) and
  test_sql_h2 testReinsertFetchedClob (in-memory table from an unclosed connection).
- test_opts collects no tests (rc 5) on both interpreters' per-file runs.

## Not problems on PyPy (tested)

C metatypes with extra C fields created from a spec; JPype's pre-3.12 hand-built type path;
`PySequence_Size` on a `__len__`-overriding bytes subclass (5 on both).

## Open threads

- Source sweep for the remaining PyPy-hostile patterns (borrowed references held across
  calls, struct access, late slot changes, GC-timing assumptions).
- The `seq[i].get()` dangling pointer in `JPIntType::setArrayRange` and the short, long
  and byte versions is already known: issue #1693, fix PR #1698 (open, in future). Confirmed
  again on 2026-12-07: 1.7.1 crashes in `_PyObject_LookupSpecial`, and the future build
  reads each item before it is freed.
