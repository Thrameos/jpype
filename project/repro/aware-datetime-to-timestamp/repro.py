"""A datetime with a time zone converted to java.sql.Timestamp.

Run: python repro.py        (JAVA_HOME set)
Exit code 1: reproduced, 0: not reproduced, 2: not shown.
"""
import datetime
import sys

import jpype


def main():
    print("JPype", jpype.__version__)
    # A fixed JVM zone, so the numbers do not depend on the machine
    jpype.startJVM("-Duser.timezone=UTC")
    Timestamp = jpype.JClass("java.sql.Timestamp")
    Instant = jpype.JClass("java.time.Instant")
    Objects = jpype.JClass("java.util.Objects")
    tz = datetime.timezone(datetime.timedelta(hours=5))
    aware = datetime.datetime(2024, 6, 1, 12, 0, 0, tzinfo=tz)
    utc = datetime.datetime(2024, 6, 1, 12, 0, 0, tzinfo=datetime.timezone.utc)
    want = int(aware.timestamp())

    control_instant = jpype.JObject(aware, Instant).getEpochSecond()
    control_utc = jpype.JObject(utc, Timestamp).toInstant().getEpochSecond()
    control_ok = control_utc == int(utc.timestamp())
    print("control: UTC -> Timestamp (UTC JVM) off by %d s" % (control_utc - int(utc.timestamp())))
    print("for comparison: aware -> Instant off by %d s" % (control_instant - want))

    got = jpype.JObject(aware, Timestamp).toInstant().getEpochSecond()
    print("JObject(aware, Timestamp): off by %d s" % (got - want))
    # Implicit conversion, as in a method or a setTimestamp argument
    text = str(Objects.requireNonNull(Timestamp @ aware).toInstant())
    print("Timestamp @ +05:00 noon ->", text, "(expected 2024-06-01T07:00:00Z)")
    if not control_ok:
        print("NOT SHOWN: control failed")
        return 2
    print("REPRODUCED" if got != want else "NOT REPRODUCED")
    return 1 if got != want else 0


if __name__ == "__main__":
    sys.exit(main())
