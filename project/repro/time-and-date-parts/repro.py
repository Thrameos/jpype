import glob
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = {}
PARTS = []


def case(fn):
    CASES[fn.__name__] = fn
    return fn


def jdk(tool):
    return os.path.join(os.environ["JAVA_HOME"], "bin", tool)


def javac(out, files=None):
    files = files or glob.glob(os.path.join(HERE, "**", "*.java"), recursive=True)
    subprocess.run([jdk("javac"), "-d", out] + files, check=True)


def child(tmp, name, *args, timeout=60):
    """Run one case in its own process and return what it printed as JSON."""
    cmd = [sys.executable, os.path.abspath(__file__), "--child", tmp, name]
    try:
        p = subprocess.run(cmd + list(args), cwd=tmp, timeout=timeout, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.TimeoutExpired:
        return {"died": "HANG"}
    for line in p.stdout.splitlines():
        if line.startswith("RESULT "):
            return json.loads(line[7:])
    return {"died": "exit %s %s" % (p.returncode, p.stderr.strip()[-300:])}


def attempt(fn):
    """'ok <value>' or 'error <type>: <first line of the message>'."""
    try:
        value = fn()
    except BaseException as ex:
        text = str(ex).strip().split("\n")[0]
        return "error %s: %s" % (type(ex).__name__, text[:120])
    return "ok %s" % (str(value)[:200],)


def part(name, reproduced, control_ok, seen):
    if not control_ok:
        word = "NOT SHOWN (the control failed)"
    else:
        word = "REPRODUCED" if reproduced else "NOT REPRODUCED"
    PARTS.append(control_ok and reproduced)
    print("%-28s %s | %s" % (name, word, seen))


def run(main):
    if sys.argv[1:2] == ["--child"]:
        result = CASES[sys.argv[3]](sys.argv[2], *sys.argv[4:])
        print("\nRESULT " + json.dumps(result))
        return
    with tempfile.TemporaryDirectory() as tmp:
        main(tmp)
    sys.exit(1 if any(PARTS) else 0)


@case
def all_(tmp):
    import datetime
    import jpype
    import jpype.protocol
    jpype.startJVM(classpath=[tmp])
    T = jpype.JClass("T")
    time = datetime.time(1, 2, 3, 456000)
    stamp = datetime.datetime(2024, 5, 6, 7, 8, 9, 456000)
    day = datetime.date(2024, 5, 6)
    return {
        "time -> java.sql.Time, millis kept": attempt(lambda: T.millis(time)),
        "time without fraction": attempt(lambda: T.millis(datetime.time(1, 2, 3))),
        "java.sql.Time -> time, microsecond": attempt(lambda: T.make(456)._py().microsecond),
        "java millis of that Time": attempt(lambda: T.millis(T.make(456))),
        "datetime -> Timestamp, nanos kept": attempt(lambda: T.nanos(stamp)),
        "Timestamp -> datetime, microsecond": attempt(
            lambda: T.stamp()._py().microsecond),
        "date -> Date": attempt(lambda: T.date(day)),
        "datetime -> Date": attempt(lambda: T.date(stamp)),
        "datetime -> java.util.Date": attempt(lambda: T.utilDate(stamp)),
        "date -> both(Date|Timestamp)": attempt(lambda: T.both(day)),
        "datetime -> both(Date|Timestamp)": attempt(lambda: T.both(stamp)),
    }


def main(tmp):
    javac(tmp)
    got = child(tmp, "all_")
    if "died" in got:
        print(got)
        return
    for k, v in got.items():
        print("  %-38s %s" % (k, v))
    g = got
    part("time fraction into Java", g["time -> java.sql.Time, millis kept"] == "ok 0",
         g["datetime -> Timestamp, nanos kept"] == "ok 456000000",
         g["time -> java.sql.Time, millis kept"])
    part("time fraction out of Java", g["java.sql.Time -> time, microsecond"] == "ok 0",
         g["java millis of that Time"] == "ok 456" and
         g["Timestamp -> datetime, microsecond"] == "ok 456000",
         g["java.sql.Time -> time, microsecond"])
    part("datetime into java.sql.Date", g["datetime -> Date"].startswith("ok"),
         g["date -> Date"].startswith("ok Date 2024-05-06"), g["datetime -> Date"])
    part("datetime beside Timestamp", g["datetime -> both(Date|Timestamp)"] != "ok Timestamp",
         g["date -> both(Date|Timestamp)"] == "ok Date", g["datetime -> both(Date|Timestamp)"])


if __name__ == "__main__":
    run(main)
