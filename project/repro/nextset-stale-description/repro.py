import ctypes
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


def javac(out):
    tool = os.path.join(os.environ["JAVA_HOME"], "bin", "javac")
    files = glob.glob(os.path.join(HERE, "**", "*.java"), recursive=True)
    if files:
        subprocess.run([tool, "-d", out] + files, check=True)


def command(tmp, name, *args):
    return [sys.executable, os.path.abspath(__file__), "--child", tmp, name] + list(args)


def parse(returncode, out, err):
    for line in out.splitlines():
        if line.startswith("RESULT "):
            return json.loads(line[7:])
    return {"died": "exit %s %s" % (returncode, err.strip()[-300:])}


def child(tmp, name, *args, timeout=60):
    """Run one case in its own process and return what it printed as JSON."""
    try:
        p = subprocess.run(command(tmp, name, *args), cwd=tmp, timeout=timeout,
                           text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.TimeoutExpired:
        return {"died": "HANG"}
    return parse(p.returncode, p.stdout, p.stderr)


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
    print("%-30s %s | %s" % (name, word, seen))


def run(main):
    if sys.argv[1:2] == ["--child"]:
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
        result = CASES[sys.argv[3]](sys.argv[2], *sys.argv[4:])
        print("\nRESULT " + json.dumps(result), flush=True)
        return
    with tempfile.TemporaryDirectory() as tmp:
        javac(tmp)
        main(tmp)
    sys.exit(1 if any(PARTS) else 0)


def derby_jars():
    found = os.environ.get("DERBY_CLASSPATH")
    if found:
        return found.split(os.pathsep)
    lib = os.path.join(HERE, "..", "..", "..", "lib")
    return [os.path.abspath(j) for j in glob.glob(os.path.join(lib, "derby*.jar"))]


@case
def sets(tmp, read_first):
    import jpype
    import jpype.dbapi2 as dbapi2
    jpype.startJVM("-Dderby.stream.error.file=" + os.path.join(tmp, "derby.log"),
                   classpath=[tmp] + derby_jars())
    cx = dbapi2.connect("jdbc:derby:memory:%s;create=true" % read_first)
    cur = cx.cursor()
    cur.execute("create table t (a int, b varchar(5))")
    cur.execute("insert into t values (1, 'x')")
    cur.execute("create procedure p() parameter style java language java "
                "reads sql data dynamic result sets 2 external name 'demo.Procs.two'")
    cur.execute("call p()")
    if read_first == "read":
        cur.description
    cur.fetchall()
    cur.nextset()
    return {"name": attempt(lambda: cur.description[0][0]), "row": attempt(cur.fetchall)}


def main(tmp):
    read = child(tmp, "sets", "read")
    unread = child(tmp, "sets", "unread")
    part("description of 2nd result", read.get("name") == "ok A",
         unread.get("name") == "ok B",
         "read before nextset: %s; not read: %s" % (read, unread))


if __name__ == "__main__":
    run(main)
