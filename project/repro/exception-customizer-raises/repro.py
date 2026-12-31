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


def run_child(tmp, hook, case):
    import jpype

    def init(cls):
        if hook == "raising":
            raise ZeroDivisionError("error from the customizer")

    class Customizer:
        __jclass_init__ = init
    jpype.JImplementationFor("Bad")(Customizer)
    jpype.startJVM(classpath=[tmp])
    Source = jpype.JClass("Source")

    if case == "lookup-first":
        try:
            jpype.JClass("Bad")
        except BaseException as e:
            print("lookup raised", type(e).__name__, flush=True)
    for i in range(2):
        try:
            if case == "callback":
                proxy = jpype.JProxy("Source$Run", dict={"run": Source.fail})
                print("java caught", Source.call(proxy), flush=True)
            else:
                Source.fail()
        except BaseException as e:
            print("python caught", type(e).__name__, str(e)[:60], flush=True)
    print("alive", flush=True)


def ok(rc, out):
    """The process lives, and each throw gives the Java exception or the
    error of the customizer.  Java sees a Python error as PyExceptionProxy,
    which carries no text."""
    throws = [x for x in out if x.startswith(("python caught", "java caught"))]
    return rc == 0 and len(throws) == 2 and all(
        "Bad" in x or "ZeroDivisionError" in x or "PyExceptionProxy" in x
        for x in throws)


def main(tmp):
    bad = False
    control = True
    for case in ["throw", "lookup-first", "callback"]:
        for hook in ["quiet", "raising"]:
            rc, out = child(tmp, hook, case)
            print("%-8s %-13s exit=%s" % (hook, case, rc))
            for line in out:
                if line.startswith(("python", "java", "lookup", "alive", "    An")):
                    print("    " + line.strip())
            if hook == "quiet":
                control = control and ok(rc, out)
            else:
                bad = bad or not ok(rc, out)
    report(bad, control)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        run_child(sys.argv[2], *sys.argv[3:])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            build(tmp)
            main(tmp)
