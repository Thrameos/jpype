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


def h2jar():
    found = os.environ.get("H2_JAR")
    if not found:
        found = glob.glob(os.path.join(HERE, "..", "..", "..", "lib", "h2*.jar"))[0]
    return os.path.abspath(found)


def connect():
    import jpype
    import jpype.dbapi2 as dbapi2
    jpype.startJVM(classpath=[h2jar()])
    return dbapi2, dbapi2.connect("jdbc:h2:mem:t")


def outcome(dbapi2, fn):
    """attempt(), noting whether an error belongs to the DB-API."""
    try:
        return "ok %r" % (fn(),)
    except dbapi2.Error as ex:
        return "dbapi %s: %s" % (type(ex).__name__, str(ex).split("\n")[0][:80])
    except BaseException as ex:
        return "other %s: %s" % (type(ex).__name__, str(ex).split("\n")[0][:80])


@case
def nextset(tmp):
    dbapi2, cx = connect()
    out = {}
    for label, read_first in (("read-before", True), ("unread", False)):
        cur = cx.cursor()
        cur.execute("select 1 as a")
        if read_first:
            cur.description
        cur.fetchall()
        out[label] = [outcome(dbapi2, cur.nextset),
                      outcome(dbapi2, lambda: cur.description),
                      outcome(dbapi2, cur.fetchone)]
    cur = cx.cursor()
    cur.execute("create table c (i int)")
    out["control: no result set"] = ["ok None", outcome(dbapi2, lambda: cur.description),
                                     outcome(dbapi2, cur.fetchone)]
    return out


@case
def types(tmp):
    dbapi2, cx = connect()
    cur = cx.cursor()
    cur.execute("create table t (a int, b int)")
    I = dbapi2.INTEGER
    out = {}

    def ins(*args, **kwargs):
        def go():
            cur.execute("insert into t values (?, ?)", [1, 2], **kwargs)
            return cur.rowcount
        return outcome(dbapi2, go)
    out["2 types"] = ins(types=[I, I])
    out["1 type"] = ins(types=[I])
    out["3 types"] = ins(types=[I, I, I])
    out["control: 1 parameter"] = outcome(
        dbapi2, lambda: cur.execute("insert into t values (?, ?)", [1]))
    out["executemany 1 type"] = outcome(
        dbapi2, lambda: cur.executemany("insert into t values (?, ?)", [[1, 2]], types=[I]).rowcount)
    return out


@case
def equality(tmp):
    import jpype.dbapi2 as d
    out = {}
    for text in ("ASCII_STREAM == URL", "ASCII_STREAM == None", "ASCII_STREAM == BINARY_STREAM",
                 "URL != CHARACTER_STREAM", "STRING == INTEGER", "STRING == None",
                 "len({ASCII_STREAM, URL})"):
        out[text] = eval(text, vars(d))
    return out


@case
def newtype(tmp):
    dbapi2, cx = connect()

    class JSONType(dbapi2.JDBCType):
        def get(self, *args):
            rc = dbapi2.JDBCType.get(self, *args)
            return ("converted", type(rc).__name__)

    JSON = JSONType("JSON")
    cur = cx.cursor()
    cur.execute("create table j (v json)")
    cur.execute("insert into j values ('[1]' format json)")
    out = {"column": outcome(dbapi2, lambda: (str(cur.execute("select v from j").description[0][1]),))}

    def fetch(**kwargs):
        cur.execute("select v from j")
        return cur.fetchone(**kwargs)
    out["types=[JSON] on fetch"] = outcome(dbapi2, lambda: fetch(types=[JSON]))
    out["default getters"] = outcome(dbapi2, fetch)
    cx2 = dbapi2.connect("jdbc:h2:mem:t2", getters=dbapi2.GETTERS_BY_NAME)
    c2 = cx2.cursor()
    c2.execute("create table j (v json)")
    c2.execute("insert into j values ('[1]' format json)")
    out["GETTERS_BY_NAME"] = outcome(dbapi2, lambda: c2.execute("select v from j").fetchone())
    return out


def main(tmp):
    got = {n: child(tmp, n) for n in ("nextset", "types", "equality", "newtype")}
    for name, res in got.items():
        for k, v in res.items():
            print("  %-9s %-30s %s" % (name, k, v))
    n, t, e, j = got["nextset"], got["types"], got["equality"], got["newtype"]
    if "died" not in n:
        control = n["control: no result set"][1] == "ok None" and \
            n["control: no result set"][2].startswith("dbapi")
        for label in ("read-before", "unread"):
            _, description, fetch = n[label]
            part("a description, " + label, description != "ok None", control, description)
            part("a fetchone, " + label, not fetch.startswith("dbapi"), control, fetch)
    control = t.get("2 types") == "ok 1" and t.get("control: 1 parameter", "").startswith("dbapi")
    part("b types= shorter", not t["1 type"].startswith("dbapi") and not t["1 type"].startswith("ok"),
         control, t["1 type"])
    part("b types= longer", t["3 types"].startswith("ok"), control, t["3 types"])
    control = e["STRING == INTEGER"] is False and e["STRING == None"] is False
    part("c ASCII_STREAM == URL", e["ASCII_STREAM == URL"] is True, control, e["ASCII_STREAM == URL"])
    part("c ASCII_STREAM == None", e["ASCII_STREAM == None"] is True, control, e["ASCII_STREAM == None"])
    control = j.get("types=[JSON] on fetch", "").startswith("ok ['converted'") or \
        "converted" in j.get("types=[JSON] on fetch", "")
    for k in ("default getters", "GETTERS_BY_NAME"):
        part("d new type, " + k.split()[0], "converted" not in j.get(k, str(j)), control, j.get(k))


if __name__ == "__main__":
    run(main)
