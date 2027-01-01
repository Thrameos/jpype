"""Run: python repro.py   (JAVA_HOME set, H2_JAR naming an H2 jar)
Exit code 1: reproduced, 0: not reproduced, 2: not shown (a control failed).
"""
import ctypes
import glob
import json
import os
import subprocess
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
PARTS = []
BAD_CONTROL = []


def h2jar():
    found = os.environ.get("H2_JAR")
    if not found:
        found = glob.glob(os.path.join(HERE, "..", "..", "..", "lib", "h2*.jar"))[0]
    return os.path.abspath(found)


def part(name, reproduced, control_ok, seen):
    if not control_ok:
        word = "NOT SHOWN (the control failed)"
        BAD_CONTROL.append(name)
    else:
        word = "REPRODUCED" if reproduced else "NOT REPRODUCED"
    PARTS.append(control_ok and reproduced)
    print("%-30s %s | %s" % (name, word, seen))


def connect():
    import jpype
    import jpype.dbapi2 as dbapi2
    jpype.startJVM(classpath=[h2jar()])
    return dbapi2, dbapi2.connect("jdbc:h2:mem:t")

def error(fn):
    try:
        return ["ok", repr(fn())]
    except BaseException as ex:
        return [type(ex).__name__, str(ex)]


def in_thread(fn):
    out = []
    t = threading.Thread(target=lambda: out.append(error(fn)))
    t.start()
    t.join()
    return out[0]


def child():
    dbapi2, cx = connect()
    cur = cx.cursor()
    cur.execute("select 1")
    out = {"thread execute": in_thread(lambda: cur.execute("select 1")),
           "thread fetchone": in_thread(cur.fetchone),
           "thread fetchall": in_thread(cur.fetchall)}
    out["call parameters=5"] = error(lambda: cur.callproc("abs", 5))
    out["call name=5"] = error(lambda: cur.callproc(5, [1]))
    cx.autocommit = True
    out["commit"] = error(cx.commit)
    out["rollback"] = error(cx.rollback)
    cur = cx.cursor()
    cx.close()
    out["closed commit"] = error(cx.commit)
    out["closed cursor()"] = error(cx.cursor)
    out["closed cursor execute"] = error(lambda: cur.execute("select 1"))
    return out


def check(r):
    for k, v in r.items():
        print("    %-24s %s: %r" % (k, v[0], v[1]))
    part("a rollback text is a tuple", r["rollback"][1].startswith("("),
         r["commit"] == ["NotSupportedError", "Autocommit is enabled"], r["rollback"][1])
    part("b closed connection, no text",
         r["closed commit"][1] == "" and r["closed cursor()"][1] == "",
         r["closed cursor execute"] == ["ProgrammingError", "Cursor is closed"],
         repr(r["closed commit"][1]))
    part("c fetch from other thread", "closed" in r["thread fetchone"][1]
         and "closed" in r["thread fetchall"][1],
         r["thread execute"] == ["ProgrammingError", "Threading error"],
         r["thread fetchone"][1])
    part("d callproc names wrong type", "not 'str'" in r["call parameters=5"][1],
         "procname must be str, not 'int'" == r["call name=5"][1],
         r["call parameters=5"][1])


if __name__ == "__main__":
    if sys.argv[1:] == ["--child"]:
        if sys.platform.startswith("linux"):
            ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
        print("\nRESULT " + json.dumps(child()))
    else:
        p = subprocess.run([sys.executable, os.path.abspath(__file__), "--child"],
                           capture_output=True, text=True, timeout=120)
        got = [l[7:] for l in p.stdout.splitlines() if l.startswith("RESULT ")]
        if not got:
            print("NOT SHOWN: exit %s %s" % (p.returncode, p.stderr.strip()[-400:]))
            sys.exit(2)
        check(json.loads(got[0]))
        sys.exit(1 if any(PARTS) else (2 if BAD_CONTROL else 0))
