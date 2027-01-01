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

def case_go(tmp):
    import jpype
    jpype.startJVM()
    u = jpype.JPackage("java").util
    lst = u.List.copyOf(u.ArrayList([1]))
    tmap = u.TreeMap({"a": 1})
    result(**{
        "None in List.copyOf": attempt(lambda: None in lst),
        "1 in TreeMap of str keys": attempt(lambda: 1 in tmap),
        "1 in TreeSet of str": attempt(lambda: 1 in u.TreeSet(["a"])),
        "control None in ArrayList": attempt(lambda: None in u.ArrayList([1])),
        "control 'z' in TreeMap": attempt(lambda: "z" in tmap),
    })


def main(tmp):
    out = child(tmp, "go")
    ok = (out.get("control None in ArrayList") == "False"
          and out.get("control 'z' in TreeMap") == "False")
    part("None in an immutable list raises",
         "NullPointerException" in out.get("None in List.copyOf", ""), ok)
    part("a key of another type in a sorted map or set raises",
         "ClassCastException" in out.get("1 in TreeMap of str keys", "")
         and "ClassCastException" in out.get("1 in TreeSet of str", ""), ok)


def run():
    if sys.argv[1:2] == ["--child"]:
        globals()["case_" + sys.argv[3]](sys.argv[2], *sys.argv[4:])
        return
    with tempfile.TemporaryDirectory() as tmp:
        main(tmp)
    sys.exit(1 if any(found) else 0)


if __name__ == "__main__":
    run()
