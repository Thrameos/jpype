# Free-threading oracle tests that are not in a PR

Failing tests produced while hardening the free-threading branch (#1515). They
were written against that branch (`jpype-project/jpype#1515`, head `78cbe79d`)
and use `test/jpypetest/common.py` from it, so copy them into `test/jpypetest/`
on a checkout of that branch to run them. Each scenario runs in its own
interpreter because the failure mode can be a crash. Run on a free-threaded
build (3.14t) with `python -m pytest -q -p no:randomly <file>`.

| File | Tests | State |
|------|-------|-------|
| `test_ft2_customizer.py` | `CustomizerThreadHandoffTest`: a `__jclass_init__` that joins a thread which calls `JClass(name)` for the same class blocks (a regression against the base, GIL on or off; 3 of 3). `CustomizerRegistrationRaceTest`: customizer registered during class creation is lost (deterministic and probabilistic; fixed upstream by #1753) | handoff is an open design question for #1515 |
| `test_ft_array_error_path.py` | A failed buffer export releases a view reference it never took, leaving another thread's memoryview on freed memory. Injected variants need a build with `-DJP_INSTRUMENTATION` (`_jpype.fault`); the real variant needs an address-space limit (`RLIMIT_AS`, Linux). 18-20 of 20 failures on the branch, 0 with the GIL on | Fixed on master by #1725 (each export has its own copy); tuned to the branch's behaviour, so on master the failing export raises `BufferError` and the injected tests need adapting |

See `../sigint_timer_race/` for the timing-race tooling.
