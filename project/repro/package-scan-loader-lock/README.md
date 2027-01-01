# A package lookup can deadlock with a system class loader that takes a lock

Wrong: `JPypePackageManager.isPackage` and `getContentMap` hold `FS_LOCK` while they call
`getResources` of the class loaders.  If that takes a loader's lock, and the thread that has
the lock looks up a package, both wait for ever.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: both threads finish.
Seen: 3 of 3 runs hang.  The script forces the order and uses a loader written for it, set
with `-Djava.system.class.loader`, so this shows that it is possible, not how often.
Control: the same run without the second lookup.  1.7.1 finishes: it has no `FS_LOCK`.
Versions: JPype master, CPython 3.12, JDK 25, Linux x86-64.
