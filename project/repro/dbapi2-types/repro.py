import glob
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def build(tmp):
    src = glob.glob(os.path.join(HERE, "*.java"))
    if src:
        javac = os.path.join(os.environ["JAVA_HOME"], "bin", "javac")
        subprocess.run([javac, "-d", tmp] + src, check=True)


def child(tmp, case, env=None, flags=(), timeout=60):
    """Run one case in its own process.  Returns (exit status, result dict)."""
    cmd = [sys.executable] + list(flags) + [os.path.abspath(__file__), "--child", tmp, case]
    try:
        p = subprocess.run(cmd, cwd=tmp, timeout=timeout, text=True,
                           errors="backslashreplace", env=dict(os.environ, **(env or {})),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.TimeoutExpired:
        print("    %s: no end after %d s" % (case, timeout))
        return "HANG", {}
    out = {}
    for line in p.stdout.splitlines():
        if line.startswith("RESULT "):
            out.update(json.loads(line[7:]))
    for key, value in out.items():
        print("    %s: %s" % (key, value))
    if p.returncode != 0:
        print("    exit status %s: %s" % (p.returncode, p.stderr.strip().splitlines()[-3:]))
    return p.returncode, out


def result(**kw):
    print("RESULT " + json.dumps(kw))
    sys.stdout.flush()


def attempt(f):
    """The value of f() as text, or the exception it raised."""
    try:
        return repr(f())
    except BaseException as ex:
        return "raised %s: %s" % (type(ex).__name__, str(ex)[:200])


found = []


def part(name, reproduced, control_ok=True):
    if not control_ok:
        print("%s: NOT SHOWN (the control failed)" % name)
        found.append(None)
        return
    found.append(reproduced)
    print("%s: %s" % (name, "REPRODUCED" if reproduced else "NOT REPRODUCED"))


def start(tmp, *args, **kwargs):
    import ctypes
    if sys.platform == "linux":
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
    import jpype
    import jpype.types
    kwargs.setdefault("classpath", [tmp])
    jpype.startJVM(*args, **kwargs)
    return jpype


def run():
    if sys.argv[1:2] == ["--child"]:
        tmp, case = sys.argv[2], sys.argv[3]
        sys.modules["__main__"].__dict__["case_" + case](tmp)
        return
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
        sys.modules["__main__"].main(tmp)
    # 1: a fault is there.  2: nothing shown because a control failed.  0: gone.
    sys.exit(1 if any(found) else 2 if None in found else 0)


def case_c(tmp):
    jpype = start(tmp, classpath=[os.environ["H2_JAR"], os.environ["SQLITE_JAR"]])
    import jpype.dbapi2 as db
    cx = db.connect("jdbc:h2:mem:a")

    class Meta:
        def __init__(self, code):
            self.code = code

        def getColumnType(self, i):
            return self.code

        def getColumnTypeName(self, i):
            return "MYTYPE"
    db.JDBCType("MYTYPE", 1111111, "getString", "setString")
    result(new_type=attempt(lambda: str(db.GETTERS_BY_TYPE(cx, Meta(1111111), 0))[:40]),
           control_type=attempt(lambda: str(db.GETTERS_BY_TYPE(cx, Meta(4), 0))[:40]))
    n = cx.connection.createNClob()
    result(nclob=attempt(lambda: db.SETTERS_BY_TYPE(cx, None, 0, type(n))._name))
    result(control_info=attempt(lambda: len(cx.typeinfo) > 0))

    class Rows:
        n = 0

        def next(self):
            self.n += 1
            return self.n == 1

        def getString(self, k):
            return "MYSTRUCT"

        def getInt(self, k):
            return 2002

        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

    class Metadata:
        def getTypeInfo(self):
            return Rows()

    class Connection:
        def getMetaData(self):
            return Metadata()
    real = cx._jcx
    cx._validate = lambda: None
    object.__setattr__(cx, "_jcx", Connection())
    result(struct=attempt(lambda: len(cx.typeinfo)))
    object.__setattr__(cx, "_jcx", real)
    for name, setters in (("by_meta", db.SETTERS_BY_META), ("by_type", db.SETTERS_BY_TYPE)):
        def insert():
            c = db.connect("jdbc:sqlite::memory:", setters=setters).cursor()
            c.execute("create table t(a int)")
            c.execute("insert into t values(?)", [1])
            return c.rowcount
        result(**{name: attempt(insert)})


def main(tmp):
    _, out = child(tmp, "c")
    part("(a) new JDBCType", "KeyError" in out.get("new_type", ""),
         not out.get("control_type", "raised").startswith("raised"))
    part("(b) typeinfo with STRUCT", "DatabaseError" in out.get("struct", ""), out.get("control_info") == "True")
    part("(c) NClob as CLOB", out.get("nclob") == "'CLOB'")
    part("(d) SETTERS_BY_META on SQLite", out.get("by_meta", "").startswith("raised"), out.get("by_type") == "1")


if __name__ == "__main__":
    run()
