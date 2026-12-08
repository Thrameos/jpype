# PyPy study (2026-12-07)

Target: PyPy 3.11.15 (PyPy 7.3.23), JDK 17, JPype master 95ba5d3c plus #1737
(fix/jmethod-own-type, which removes the FunctionType base of `_JMethod`). Setup: `uv python
install pypy3.11`, a venv, `pip install -e .`, then copy `native/_jpype.so` to
`site-packages/_jpype.pypy311-pp73-x86_64-linux-gnu.so` (J2).

The commits titled "PyPy study: ..." are every change made to get the suite running
(native/ and jpype/); the rest of the branch is master and #1737. They are study
workarounds, not proposed fixes. They leave CPython unchanged (see "CPython" below).

`results.tsv` is the final per-file run (with numpy): test file, exit code, pytest summary line.

## Result

Per-file pytest run (`-p no:randomly`, each test file in its own process). test_opts
collects no tests on either interpreter and is left out of the file counts.

| Run | files pass | files fail | files abort | passed | failed+errors |
|---|---|---|---|---|---|
| First run that started the JVM | 43 | 12 | 46 | 457 | 537 |
| After the built-in slot workarounds | 45 | 44 | 12 | 920 | 686 |
| Final, without numpy | 83 | 17 | 1 | 1713 | 33 |
| Final, with numpy 2.4.6 | 83 | 17 | 1 | 1892 | 33 |
| With the C3 fallback (P2), numpy | 84 | 17 | 0 | 1896 | 33 |

The logs of the first two runs were not kept. Part of the drop in errors after the second
run is the SQL test jars being copied into `lib/`, a setup omission, not a PyPy issue.
Without numpy 417 tests were skipped; with it, 238. With numpy, test_buffer fails once
(P11) and test_sql_h2 passed (its failure is intermittent), so the counts stay the same.
`results.tsv` is the run with numpy.

## Reproducing

`./run_probes.sh python3.12 out-cpython` and `./run_probes.sh pypy3.11 out-pypy` build
every C probe for that interpreter, run each `run_*.py`, the metatype variants and the
pure-Python scripts, and print the output with each exit status. Compare the two outputs.
None of them uses JPype, except `signal-stress/stress.py`.

## PyPy bugs or deviations (candidates to report to PyPy)

P1. **Crash: a C slot of a metatype called on a class still being created.** A C `mro`
    method crashes in `type_attach` (`create_ref` of the half-built type); so does a
    Python `mro` together with a C `tp_getattro` (through `validate_custom_mro`).
    `metatype-mro/`: the three `.c` files all define module `meta`, so each is built in
    its own directory. On PyPy `meta_mro.c` crashes with `run.py call`, `run.py hand` and
    `run2.py cmro`; `meta_getattro.c` crashes with `run2.py pymro`; `meta.c` (no C `mro`
    or `tp_getattro`) runs. All run on CPython. JPype workaround: `mro` and
    `__getattribute__` of the metaclass defined in Python on PyPy.

P2. **C3 order enforced even with a custom `mro()`.** PyPy rejects bases that have no C3
    order even when the metaclass defines `mro()`; CPython uses the custom `mro()` without
    checking. `pure-python/custom_mro2.py` (`custom_mro.py` is the same hierarchy in a
    C3-consistent order, which works on both). Java allows hierarchies with no C3 order:
    `jpype.mro.MultipleInterfaces implements ICombined1, ICombined2` with
    `ICombined1 extends IA, IB` and `ICombined2 extends IB, IA` cannot be represented on
    PyPy with any order of bases. Before the fallback below, test_mro aborted: the
    TypeError, then a SIGABRT while the half-built class is finalized, which is not
    isolated without JPype. JPype workarounds: superclass first (`PyJPClass_getBases`,
    native/python/pyjp_class.cpp), then drop any base that another base already derives
    from (`_jclassPre`, jpype/_jclass.py). If the bases still have no C3 order, the last
    interfaces are dropped until they do and the Python members of each dropped interface
    (customizer methods, constants, nested classes) are copied into the class
    (`_c3Bases`). isinstance and issubclass are unaffected, as JPype's metaclass asks
    Java; test_mro now checks them, a constant, a default method and a customizer method
    across such a hierarchy, and passes on both PyPys.

P3. **Built-in slots that are NULL.** `PyType_Type.tp_traverse` and `tp_clear`, and
    `tp_richcompare` of `PyLong_Type`, `PyFloat_Type` and `PyUnicode_Type`
    (`c-api-probes/slots.c`, `run_slots.py`). JPype workaround: skip the NULL
    `tp_traverse`/`tp_clear` of the type base, and compare through `int.__lt__` and so on
    (`PYJP_BASE_RICHCOMPARE` in pyjp.h).

P4. **`nb_int` of `int` dispatches back to the subclass.** Calling
    `PyLong_Type.tp_as_number->nb_int(self)` from a subclass's own `nb_int` recurses on
    PyPy (RecursionError), from the C type and from a Python subclass of it. The same calls
    for `tp_repr`, `tp_str`, `tp_hash`, `nb_index`, `float`'s `tp_repr`, `str`'s
    `tp_repr` and `object`'s `tp_getattro` do not (`c-api-probes/redispatch.c`,
    `run_redispatch.py`). From Python, `int.__int__(self)` and `int.__index__(self)` in an
    `__int__` override recurse too (`pure-python/int_subclass.py`). JPype workaround:
    `int.__add__(self, 0)`.

P5. **`PyUnicode_Concat(str_subclass, str)` dispatches to the subclass's `nb_add`.**
    `c-api-probes/capi2.c`, `run_capi2.py`. Hit by `JChar("x") + "test"`. JPype workaround:
    `str.__add__`.

P6. **`PySequence_Check` differs for subclasses of a C type with `mp_subscript`.** For a
    C heap type with `mp_subscript` and `sq_length`, a Python subclass that defines
    `__getitem__` is a sequence on CPython and not on PyPy (`c-api-probes/seqcheck.c`,
    `run_seqcheck2.py`; `run_seqcheck.py` and `run_seqcheck3.py` are cases that agree).
    In JPype, `PySequence_Check` of a Java array is true on CPython and false on PyPy,
    which breaks `a[1:3] = b[1:4]` and `JArray(JDouble)(other_array)` ("can only assign a
    sequence"). The JPype case is not yet reduced to a standalone probe. JPype workaround:
    accept JPype arrays explicitly in `JPArray::setRange`.

P7. **Buffer shape taken from an overridden `__len__`.** For `class q(bytes)` with
    `__len__` returning 5 around 3 bytes, PyPy's `PyObject_GetBuffer` reports
    `shape[0] == 5`; CPython reports 3 (`c-api-probes/capi3.c`, `run_capi3.py`). JPype
    trusts the shape, so `JArray(JInt)(5)[:] = q(...)` reads 2 bytes past the buffer and
    stores them instead of raising "mismatched size". 7 primitive-array test failures. Not
    worked around.

P8. **`PyErr_CheckSignals()` does not deliver a signal requested by
    `_thread.interrupt_main()`;** the KeyboardInterrupt comes later, at a bytecode
    boundary (`c-api-probes/checksig.c`, `run_checksig.py`). CPython JPype requests the
    signal with `PyErr_SetInterruptEx`, which PyPy lacks; on PyPy the branch uses
    `_thread.interrupt_main()` instead. JPype's SIGINT handling then interrupts the main
    Java thread and relies on `PyErr_CheckSignals()` in `JPJavaError::toPython` to return
    early. On PyPy the check finds nothing, the conversion makes Java calls with the
    interrupt flag set, one throws `InterruptedException: sleep interrupted`
    (JPypeContext.clearInterrupt), and the `catch(...)` in `JPJavaError::toPython`
    fail-fasts the process. `signal-stress/stress.py 10` (uses JPype) aborts every run on
    PyPy; on CPython 3.12, 3 runs of 10 s (about 140k conversions and 35k interrupts each)
    had no failure. Both test_signals failures. Not worked around.

P9. **A `pickle.Unpickler` subclass cannot call `pickle.Unpickler.__init__`**
    (`_pickle.Unpickler` has only `__new__`). `pure-python/unpickler_subclass.py`. All
    test_pickle failures (`jpype.pickle.JUnpickler`). Not worked around.

P10. **`PyObject_GetBuffer(bytes, PyBUF_WRITABLE)` raises ValueError, not BufferError.**
    `c-api-probes/wbuf.c`, `run_wbuf.py`. One test_fault assertion.

P11. **Copying a strided buffer exported from C ignores the strides.** For a buffer of
    shape (3,) and stride 8 over the ints 0..5, `memoryview.tobytes()` and `bytes()` give
    0, 1, 2 instead of 0, 2, 4; `tolist()` and numpy read it correctly, and a strided
    memoryview sliced in Python copies correctly (`c-api-probes/strided.c`,
    `run_strided.py`). Silent wrong data: `bytes(JArray(JInt)(...)[::2])` (test_buffer
    testSlice, which runs only with numpy). Not worked around.

## PyPy 3.12 (v8.1.1)

PyPy v8.1.1 (2026-12-03) dropped Python 3.11. On PyPy 3.12.15 (v8.1.1) every
reproduction was run again: P9 and P10 are fixed; P1 to P8 and P11 behave as on 3.11.

JPype builds against it unchanged and runs (no numpy: there is no PyPy 3.12 numpy wheel
yet). Results in `results-pypy312.tsv`:

| Run | files pass | files fail | files abort | passed | failed+errors |
|---|---|---|---|---|---|
| PyPy 3.12 v8.1.1, without numpy | 84 | 16 | 1 | 1719 | 28 |
| With the C3 fallback (P2) | 84 | 17 | 0 | 1722 | 29 |

(test_sql_h2's one failure comes and goes on both PyPys: see "Test-suite assumptions".)

Compared with 3.11: test_pickle and test_fault pass (P9, P10), test_gc_reflection has one
failure fewer, and two failures are new:

P12. **`PySequence_Size` and `PySequence_GetItem` refuse a type that has `sq_length`.**
    For a C heap type with `sq_length`, `mp_subscript` and `mp_ass_subscript` (the slots of
    JPype's array type), and for a Python subclass of it, PyPy 3.12 v8.1.1 raises
    "'X' is not a sequence" from `PySequence_Size`; CPython and PyPy 3.11 return the
    length. `PySequence_GetItem` raises on PyPy 3.12 and CPython, and works on PyPy 3.11
    (`c-api-probes/seqsub.c`, `run_seqsub.py`). `PyObject_Length` works on all three.
    Hit by `JArray(JDouble)(other_array[0:2])` and `a[1:3] = b[1:4]` (two test_array
    failures on 3.12). This probe also shows `PySequence_Check` false on CPython for that
    shape, so why JPype's array classes pass it on CPython (P6) is still unexplained.

- test_leak testInvokeLeak ("Potential leak found") fails on 3.12; not examined yet.

## JPype portability (code that assumes CPython)

J1. **Direct struct access** does not compile: `func_code`, `im_func`, PyLong digits,
    `PyBaseExceptionObject::args`, `PyErr_SetInterruptEx`. Replaced with public API on
    PyPy. (`args` is read through `BaseException.args`'s descriptor: the Python exception
    class's `args` property reads `_args`, which would land back in the replacement.)

J2. **The extension filename has no ABI tag.** native/CMakeLists.txt uses
    `Python3_add_library(_jpype MODULE ...)` without `WITH_SOABI` and forces
    `SUFFIX ".so"`; PyPy only imports the tagged name. Worked around by copying the file.

J3. **Slot pointers called directly, and sentinel dicts compared by identity.**
    `PyJPClass_Type->tp_call` is NULL on PyPy, and so is `Py_TYPE(self)->tp_new` of an
    array class made at run time (array slicing); both are called through the object
    protocol on PyPy. PyPy copies the keyword dicts JPype passes as sentinels, so on PyPy
    the sentinels carry a marker key that is checked instead of identity.

J4. **`gc.callbacks` does not exist** (PyPy has `gc.hooks`). The GC link is skipped on
    PyPy, so Java and Python garbage collection are not coordinated there.

J5. #1737 removes the "function is not an acceptable base type" error (`_JMethod`).

## CPython

The branch does not change CPython behaviour. Native changes are under
`#if defined(PYPY_VERSION)`, except checks that never fire on CPython: NULL tests on
`tp_traverse`/`tp_clear` of the type base (always set on CPython) and a block scope in
`JPGarbageCollection::init` that releases two references a little earlier. The Python
change tests `sys.implementation.name`.

## Test-suite assumptions (not JPype bugs)

- `sys.getrefcount`, `gc.is_tracked`, `gc.callbacks` and `__sizeof__` missing:
  test_proxy, test_thread, test_typerefs, test_gc_reflection, test_gcfree_leaves.
- Deferred finalization (no reference counting): test_leak2 (4; the Tracer counts 100
  live objects) and, intermittently, test_sql_h2 testReinsertFetchedClob (an in-memory
  table kept by an unclosed connection).

## Not problems on PyPy (tested)

C metatypes with extra C fields created from a spec; JPype's pre-3.12 hand-built type path;
`PySequence_Size` on a `__len__`-overriding bytes subclass (5 on both).

## Open threads

- Sweep the source for the remaining PyPy-hostile patterns (borrowed references held
  across calls, struct access, late slot changes, GC-timing assumptions).
- Run the tests skipped for want of numpy.
