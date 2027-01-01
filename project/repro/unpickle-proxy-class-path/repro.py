import ctypes
import glob
import json
import os
import subprocess
import sys
import tempfile

try:
    ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)  # no core dump from a crashing child
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))


def javac(out, files=None, tool="javac", extra=()):
    files = files or glob.glob(os.path.join(HERE, "**", "*.java"), recursive=True)
    exe = os.path.join(os.environ["JAVA_HOME"], "bin", tool)
    subprocess.run([exe, "-d", out] + list(extra) + files, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def child(tmp, case, *args, timeout=60):
    """Run one case in its own process.  Returns the result dict."""
    cmd = [sys.executable, os.path.abspath(__file__), "--child", tmp, case] + list(args)
    try:
        p = subprocess.run(cmd, cwd=tmp, timeout=timeout, text=True,
                           errors="backslashreplace",
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.TimeoutExpired:
        print("    HANG")
        return {}
    out = {}
    for line in p.stdout.splitlines():
        if line.startswith("RESULT "):
            out = json.loads(line[7:])
    for key, value in out.items():
        print("    %s: %s" % (key, value))
    if p.returncode != 0:
        print("    exit status %s: %s" % (p.returncode, p.stderr.strip().splitlines()[-3:]))
    return out


def result(**kw):
    print("RESULT " + json.dumps(kw))
    sys.stdout.flush()


def attempt(f):
    """The value of f() as text, or the exception it raised."""
    try:
        return repr(f())
    except BaseException as ex:
        lines = str(ex).strip().splitlines() or [""]
        return "raised %s: %s" % (type(ex).__name__, lines[0][:160])


found = []


def part(name, reproduced, control_ok=True):
    if not control_ok:
        print("%s: NOT SHOWN (the control failed)" % name)
        found.append(True)
        return
    found.append(reproduced)
    print("%s: %s" % (name, "REPRODUCED" if reproduced else "NOT REPRODUCED"))

def case_go(tmp, when):
    import io
    import jpype
    from jpype.pickle import JPickler, JUnpickler
    ext = os.path.join(tmp, "ext")
    jpype.startJVM(classpath=[ext] if when == "start" else [])
    if when == "later":
        jpype.addClassPath(ext)

    def round_trip(make, read):
        buf = io.BytesIO()
        JPickler(buf).dump(make())
        buf.seek(0)
        return read(JUnpickler(buf).load())

    result(plain=attempt(lambda: round_trip(
        lambda: jpype.JClass("rp.Plain")(), lambda o: int(o.v))),
        proxy=attempt(lambda: round_trip(
            lambda: jpype.JClass("rp.Make").make(), lambda o: str(o.name()))))


def main(tmp):
    javac(os.path.join(tmp, "ext"))
    start = child(tmp, "go", "start")
    later = child(tmp, "go", "later")
    part("the proxy cannot be loaded",
         "ClassNotFoundException" in later.get("proxy", ""),
         start.get("proxy") == "'sq'" and later.get("plain") == "7")


def run():
    if sys.argv[1:2] == ["--child"]:
        globals()["case_" + sys.argv[3]](sys.argv[2], *sys.argv[4:])
        return
    with tempfile.TemporaryDirectory() as tmp:
        main(tmp)
    sys.exit(1 if any(found) else 0)


if __name__ == "__main__":
    run()
