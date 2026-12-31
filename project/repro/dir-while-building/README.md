# dir() of a Java class can raise while another thread creates the class

**Claim.** `dir()` of a class can raise while another thread uses that class for
the first time.

## Run
    javac -d classes demo/*.java
    PYTHON_GIL=0 python3.14t repro.py race 500
    PYTHON_GIL=0 python3.14t repro.py warm 500     # control
    PYTHON_GIL=0 python3.14t repro.py plain 500    # no Java class

One thread asks for a new class. The other asks for it up to 3 ms later and calls
`dir()` on it until the first has finished.

## Expected
`dir()` returns a list: `rounds_raised=0`.

## Seen
12 runs of 500 rounds for each row; the number is rounds in which `dir()` raised.

| build | `race` | `warm` (control) | `plain` |
|---|---|---|---|
| 1.8.2.dev0, Python 3.14t, GIL off | 857 of 6000, in 12 of 12 runs | 0 of 6000 | 1792 of 6000 |
| 1.8.2.dev0, Python 3.14t, GIL on | 0 of 6000 | 0 of 6000 | 0 of 6000 |
| 1.8.2.dev0, Python 3.12 | 0 of 6000 | 0 of 6000 | 0 of 6000 |
| 1.7.1, Python 3.12 | 0 of 6000 | 0 of 6000 | 0 of 6000 |

    RuntimeError('dictionary changed size during iteration')
    RuntimeError('dictionary keys changed during iteration')     (`race` only, less often)

It needs a free-threaded Python with the GIL off. The class is visible to other
threads before its inner classes are added to it, and each one added changes the
dictionary that `dir()` reads.

`plain` shows that Python itself does this: `dir()` of an ordinary Python class
raises the first of these when another thread sets attributes on it. JPype's part is
that it changes the class after other threads can see it.

## Control
`warm`: the class was used once before the threads start; nothing else differs.
It never raises. It makes fewer `dir()` calls than `race`, because the first
thread finishes sooner.
