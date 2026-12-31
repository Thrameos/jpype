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


CHECKS = ["repr", "args", "isinstance"]


def run_child(tmp, kind, how, check):
    import jpype
    jpype.startJVM(classpath=[tmp])
    Source = jpype.JClass("Source")
    if how == "thrown":
        try:
            getattr(Source, "throw_" + kind)()
        except BaseException as ex:
            e = ex
    else:
        e = getattr(Source, "return_" + kind)()
    if check == "repr":
        print(repr(e))
    elif check == "args":
        print(e.args)
        assert e.args
    else:
        print(isinstance(e, jpype.JException))
        assert isinstance(e, jpype.JException)


def main(tmp):
    bad = False
    control = True
    for how in ["thrown", "returned"]:
        for check in CHECKS:
            for kind in ["named", "anonymous"]:
                rc, out = child(tmp, kind, how, check)
                print("%-9s %-8s %-10s exit=%s %s" % (kind, how, check, rc, out[:1]))
                if kind == "named":
                    control = control and rc == 0
                else:
                    bad = bad or rc != 0
    report(bad, control)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        run_child(sys.argv[2], *sys.argv[3:])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            build(tmp)
            main(tmp)
