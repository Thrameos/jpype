# The overload cache takes a new object at an old address for the old one

Wrong: a method remembers the overload of its last call under the addresses of the argument
types; for a function, of its code; for a bound method, of its function.  When the old one is
freed and a new one gets the address, the new one gets the old overload, with no error.

* Classes: after `Math.abs` of an object with `__float__`, an object with only `__index__`
  gets the `double` version.
* Functions and bound methods: after `f(lambda x)` ran `f(Consumer)`, a `*a` function at the
  same address runs `f(Consumer)` too.  A first call with it raises ambiguity.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: the choice of a first call.
Seen: 3 of 3 runs, and classes on 1.7.1.  The script forces the collections; classes made in a
loop also hit it with the automatic collector.  Code objects of a module's own `def` and
`lambda` are not freed, so functions need compiled or generated code.
Cause: `JPMethodMatch::JPMethodMatch` hashes addresses, and the cache keeps no reference.
Control: the same calls while the first class is alive, and a first call with the function.
Versions: JPype master and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
