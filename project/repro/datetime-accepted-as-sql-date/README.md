# A datetime is taken for java.sql.Date: its time is dropped, and Date or Timestamp is ambiguous

Wrong: a `datetime` given for a `java.sql.Date` loses its time silently, and with overloads for `Date` and `Timestamp` the call is ambiguous.

Run: `python repro.py` with `JAVA_HOME` set.

Expected: the `Timestamp` overload.

Seen: a `Date`; `TypeError: Ambiguous overloads`. 3 of 3 runs on master.

Control: a `date` picks the `Date` overload.

Cause (from reading the code): the conversion to `java.sql.Date` takes every `instanceof=datetime.date`, and a `datetime` is a `date`.

Versions: JPype master (`cbcc5e94`) and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
