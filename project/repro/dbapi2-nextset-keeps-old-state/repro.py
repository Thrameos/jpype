import glob
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def jdk(tool):
    return os.path.join(os.environ["JAVA_HOME"], "bin", tool)


def javac(out, files):
    subprocess.run([jdk("javac"), "-d", out] + files, check=True)


def build(tmp):
    src = glob.glob(os.path.join(HERE, "*.java"))
    if src:
        javac(tmp, src)


def child(tmp, case, *args, env=None, timeout=60):
    """Run one case in its own process.  Returns (exit status, result dict)."""
    cmd = [sys.executable, os.path.abspath(__file__), "--child", tmp, case] + list(args)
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
        return "%s" % (repr(f()),)
    except BaseException as ex:
        return "raised %s: %s" % (type(ex).__name__, str(ex).split("\n")[0][:200])


found = []


def part(name, reproduced, control_ok):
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
        sys.modules["__main__"].__dict__["case_" + case](tmp, *sys.argv[4:])
        return
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
        sys.modules["__main__"].main(tmp)
    # 1: the fault is there.  2: nothing shown because a control failed.  0: gone.
    sys.exit(1 if any(found) else 2 if None in found else 0)


def case_derby(tmp, read):
    javac(tmp, [os.path.join(HERE, "demo", "Procs.java")])
    jpype = start(tmp, "-Dderby.stream.error.file=" + os.path.join(tmp, "derby.log"),
                  classpath=[tmp] + os.environ["DERBY_CLASSPATH"].split(os.pathsep))
    import jpype.dbapi2 as dbapi2
    cur = dbapi2.connect("jdbc:derby:memory:%s;create=true" % read).cursor()
    cur.execute("create table t (a int, b varchar(5))")
    cur.execute("insert into t values (1, 'x')")
    cur.execute("create procedure p() parameter style java language java "
                "reads sql data dynamic result sets 2 external name 'demo.Procs.two'")
    cur.execute("call p()")
    if read == "read":
        cur.description
    cur.fetchall()
    cur.nextset()
    result(name=attempt(lambda: cur.description[0][0]))


def case_end(tmp, read):
    jpype = start(tmp, classpath=[os.environ["H2_JAR"]])
    import jpype.dbapi2 as dbapi2
    cur = dbapi2.connect("jdbc:h2:mem:t").cursor()
    cur.execute("select 1 as a")
    if read == "read":
        cur.description
    result(nextset=attempt(cur.nextset), after=attempt(lambda: cur.description))


def main(tmp):
    _, read = child(tmp, "derby", "read")
    _, unread = child(tmp, "derby", "unread")
    part("the description of the first set is kept", read.get("name") == "'A'", unread.get("name") == "'B'")
    for how in ("read", "unread"):
        _, out = child(tmp, "end", how)
        part("after the last set, description %s before" % how, out.get("after") != "None",
             out.get("nextset") == "None")


if __name__ == "__main__":
    run()
