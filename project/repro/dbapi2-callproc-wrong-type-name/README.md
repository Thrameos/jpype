# dbapi2: callproc() names the wrong type for parameters that are no sequence

Wrong: `callproc(name, 5)` says `parameters must be sequence, not 'str'`.

Run: `python repro.py` with `JAVA_HOME` set and `H2_JAR` naming an H2 jar.

Expected: `not 'int'`.

Seen: `not 'str'`. 3 of 3 runs on master.

Control: a procedure name of 5 says `procname must be str, not 'int'`.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
