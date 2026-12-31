import glob
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def build(tmp):
    javac = os.path.join(os.environ["JAVA_HOME"], "bin", "javac")
    src = glob.glob(os.path.join(HERE, "*.java"))
    subprocess.run([javac, "-d", tmp] + src, check=True)


def child(tmp, *args, timeout=60):
    """Run one case in its own process.  Returns (exit status, output lines)."""
    cmd = [sys.executable, os.path.abspath(__file__), "--child", tmp] + list(args)
    try:
        p = subprocess.run(cmd, cwd=tmp, timeout=timeout, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return "HANG", []
    return p.returncode, p.stdout.splitlines()


def report(reproduced, control_ok):
    if not control_ok:
        print("NOT REPRODUCED (the control failed, so nothing is shown)")
        sys.exit(0)
    print("REPRODUCED" if reproduced else "NOT REPRODUCED")
    sys.exit(1 if reproduced else 0)


CALLS = {
    "toString(int)": (lambda o: o.toString(1), "I.toString(int)"),
    "hashCode(int)": (lambda o: o.hashCode(1), 42),
    "equals(String)": (lambda o: o.equals("s"), True),
}


def run_child(tmp, kind):
    import jpype
    jpype.startJVM(classpath=[tmp])
    Source = jpype.JClass("Source")
    I = jpype.JClass("Source$I")
    if kind == "cast":
        obj = jpype.JObject(Source.publicClass(), I)
    else:
        obj = getattr(Source, kind)()
    for name, (call, expected) in CALLS.items():
        try:
            got = call(obj)
        except Exception as e:
            got = type(e).__name__
        print("%s|%s|%s|%r" % (name, "ok" if got == expected else "WRONG",
                               type(obj).__name__, got))
    # Control: a name that java.lang.Object does not have.
    print("name(int)|%s|-|%r" % ("ok" if obj.name(1) == "I.name(int)" else "WRONG", obj.name(1)))
    print("toString()|%s|-|-" % ("ok" if obj.toString() == "impl" else "WRONG"))


def main(tmp):
    bad = False
    control = True
    for kind in ["publicClass", "anonymousClass", "cast"]:
        rc, out = child(tmp, kind)
        print(kind, "exit=%s" % rc)
        control = control and rc == 0
        for line in out:
            name, state, cls, got = line.split("|")
            print("    %-15s %-5s %s %s" % (name, state, cls, got))
            if name.startswith(("name(", "toString()")):
                control = control and state == "ok"
            else:
                bad = bad or state != "ok"
    report(bad, control)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        run_child(sys.argv[2], *sys.argv[3:])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            build(tmp)
            main(tmp)
