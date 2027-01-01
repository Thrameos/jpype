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

def child():
    dbapi2, cx = connect()
    cur = cx.cursor()
    cur.execute("create table t (s varchar(5))")
    cur.execute("select s from t")
    code = cur.description[0][1]
    STRING, CHAR, NUMBER = dbapi2.STRING, dbapi2.CHAR, dbapi2.NUMBER
    return {"type_code": repr(code),
            "STRING == CHAR": STRING == CHAR,
            "hashes equal": hash(STRING) == hash(CHAR),
            "len({STRING, CHAR})": len({STRING, CHAR}),
            "code == STRING": code == STRING,
            "code in (STRING, NUMBER)": code in (STRING, NUMBER),
            "code in {STRING, NUMBER}": code in {STRING, NUMBER},
            "{STRING: 1}.get(code)": {STRING: 1}.get(code),
            "STRING != NUMBER": STRING != NUMBER,
            "{STRING: 1}.get(STRING)": {STRING: 1}.get(STRING)}


def check(r):
    for k, v in r.items():
        print("    %-28s %r" % (k, v))
    control = r["STRING != NUMBER"] and r["{STRING: 1}.get(STRING)"] == 1
    part("equal with unequal hashes", r["STRING == CHAR"] and not r["hashes equal"],
         control, "len of the set: %s" % r["len({STRING, CHAR})"])
    control = control and r["code == STRING"] and r["code in (STRING, NUMBER)"]
    part("type_code not found in a set", not r["code in {STRING, NUMBER}"], control,
         r["code in {STRING, NUMBER}"])
    part("type_code not found in a dict", r["{STRING: 1}.get(code)"] is None, control,
         r["{STRING: 1}.get(code)"])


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
