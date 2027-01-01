# import of a class in a package named like a keyword raises KeyError

Wrong: `import org.x.in_.Foo` (Java package `org.x.in`) raises `KeyError`.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: it imports, as `from org.x.in_ import Foo` does.

Seen: `KeyError: 'org.x.in_'`. 3 of 3 runs on master.

Control: `from org.x.in_ import Foo`, and `import org.x.out.Bar`.

Cause (from reading the code): `_JImportLoader.find_spec` unwraps the name and returns a spec with the unwrapped name, so `create_module` looks for a parent that is not in `sys.modules`.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
