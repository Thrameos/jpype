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


def jarfile():
    found = os.environ.get("HSQLDB_JAR")
    if not found:
        found = glob.glob(os.path.join(HERE, "..", "..", "..", "lib", "hsqldb*.jar"))[0]
    return os.path.abspath(found)


@case
def sets(tmp, read_first):
    import jpype
    import jpype.dbapi2 as dbapi2
    jpype.startJVM(classpath=[jarfile()])
    cx = dbapi2.connect("jdbc:hsqldb:mem:t", user="SA", password="")
    cur = cx.cursor()
    cur.execute("create table t (a int, b varchar(5))")
    cur.execute("insert into t values (1, 'x')")
    cur.execute("create procedure p() reads sql data dynamic result sets 2\n"
                "begin atomic\n"
                " declare c1 cursor with return for select a from t;\n"
                " declare c2 cursor with return for select b from t;\n"
                " open c1; open c2;\n"
                "end")
    cur.execute("call p()")
    while cur.resultSet is None:
        cur.nextset()
    if read_first == "read":
        cur.description
    cur.fetchall()
    cur.nextset()
    return {"name": attempt(lambda: cur.description[0][0]), "row": attempt(cur.fetchall)}


def main(tmp):
    read = child(tmp, "sets", "read")
    unread = child(tmp, "sets", "unread")
    print("  first description read    ", read)
    print("  first description not read", unread)
    part("description of 2nd result", read.get("name") != "ok B",
         unread.get("name") == "ok B", "%s, row %s" % (read.get("name"), read.get("row")))


if __name__ == "__main__":
    run(main)
