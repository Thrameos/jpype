# `cursor.parameters` raises `KeyError` for a JDBC type code JPype does not know

One parameter with such a code fails the whole description.  The codes of `STRUCT`, `DISTINCT`,
`DATALINK` and `REF_CURSOR` are missing, and so is every vendor code (Oracle uses -101 for a
timestamp with time zone).  Shown with a stand-in for the driver's metadata; no driver at hand
reports such a code.  Near: #1903, part (b) of the types: the same table in `typeinfo`.

Run: `python repro.py` with `JAVA_HOME` set.
Expected: the other parameters, and this one with some type.
Control: `VARCHAR`.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
