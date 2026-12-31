# A conversion from one Java class to an array type admits other Java arrays

## Claim
`JConversion("int[]", instanceof=SomeJavaClass)` changes which other Java
arrays are accepted for `int[]`: they are converted element by element into a
new array, so overload choice can change and Java's writes are lost.

## Run
    python repro.py            # exit 1 while the fault is there, 0 when gone
    python repro.py control    # the only difference: registered from a Python class

Needs `javac` (`JAVA_HOME` or `PATH`). `Harness.java` is compiled to a temporary
directory.

## Expected
A conversion from `java.util.ArrayList` affects arguments that are
`ArrayList`s. No other call changes.

## Seen (5 runs of each mode on each build)
With only `int[]` given a conversion, and `f(int[])`, `f(Object)`,
`g(int[], Object)`, `g(Object, long)`:

| call | before | after, 1.8.2.dev0 | after, 1.7.1 |
|---|---|---|---|
| `f(short[])` | `f(Object)` | `f(int[])`, on a copy | `f(int[])`, on a copy |
| `g(short[], 5)` | `g(Object, long)` | `TypeError`, ambiguous | `g(Object, long)` |

With a conversion given to each of 15 array types, 64 of the 225 (passed,
parameter) pairs stop being "none". The run prints the full table.

| build | accepted, on a copy | rated only "explicit", call raises `TypeError` |
|---|---|---|
| 1.8.2.dev0, Python 3.12 | 63 | 1 |
| 1.8.2.dev0, Python 3.14t, GIL off | 63 | 1 |
| 1.7.1, Python 3.12 | 47 | 17 |

In every accepted pair Java writes into a copy and the caller's array is
unchanged. In short: a primitive array becomes acceptable for arrays of wider
primitives and `Object[]` (on 1.8.2.dev0 also their boxes), and a boxed or
`Object[]` array becomes acceptable for the primitive array of its contents.
Some of this depends on the elements: the arrays used here hold two small
values each.

The converter function is never called for these arrays.

## Control
Registering the same converter from a plain Python class changes 0 of 225 pairs
and neither call.
