import glob
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def javac(tmp, *sources):
    exe = os.path.join(os.environ["JAVA_HOME"], "bin", "javac")
    subprocess.run([exe, "-d", tmp] + list(sources), check=True)


def child(tmp, *args, env=None, timeout=60):
    """Run one case in its own process.  Returns (exit status, output lines)."""
    cmd = [sys.executable, "-u", os.path.abspath(__file__), "--child", tmp] + list(args)
    try:
        p = subprocess.run(cmd, cwd=tmp, timeout=timeout, text=True, env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except subprocess.TimeoutExpired:
        return "HANG", []
    return p.returncode, p.stdout.splitlines()


def show(title, rc, out):
    print("%s: exit=%s" % (title, rc))
    for line in out:
        print("    " + line)


def report(reproduced, control_ok):
    if not control_ok:
        print("NOT REPRODUCED (the control failed, so nothing is shown)")
        sys.exit(0)
    print("REPRODUCED" if reproduced else "NOT REPRODUCED")
    sys.exit(1 if reproduced else 0)


def attempt(label, fn):
    try:
        print("%s -> %r" % (label, fn()))
    except BaseException as ex:
        print("%s -> raised %s: %s" % (label, type(ex).__name__,
                                       str(ex).split("\n")[0][:150]))


def run_child(tmp):
    import jpype
    jpype.startJVM(classpath=[tmp])
    Other = jpype.JClass("Other")
    attempt("control Other.INSTANCE.greet()", lambda: str(Other.INSTANCE.greet()))
    Outer = jpype.JClass("Outer")
    attempt("Outer.Companion", lambda: Outer.Companion)
    attempt("Outer.Companion.greet()", lambda: str(Outer.Companion.greet()))
    attempt("Outer().Companion", lambda: Outer().Companion)
    attempt("names in dir(Outer) with Companion",
            lambda: [n for n in dir(Outer) if "Companion" in n])
    attempt("reflection: Outer.class_.getField('Companion').get(None).greet()",
            lambda: str(Outer.class_.getField("Companion").get(None).greet()))
    attempt("greet through a new instance: Outer.Companion().greet()",
            lambda: str(Outer.Companion().greet()))


def main(tmp):
    javac(tmp, *[os.path.join(HERE, n) for n in ["Outer.java", "Other.java", "Main.java"]])
    java = os.path.join(os.environ["JAVA_HOME"], "bin", "java")
    p = subprocess.run([java, "-cp", tmp, "Main"], capture_output=True, text=True, timeout=60)
    show("plain Java", p.returncode, (p.stdout + p.stderr).splitlines())
    rc, out = child(tmp)
    show("Python", rc, out)
    control = p.returncode == 0 and "control Other.INSTANCE.greet() -> 'hello'" in out
    bad = "Outer.Companion.greet() -> 'hello'" not in out
    report(bad, control)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        run_child(sys.argv[2], *sys.argv[3:])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            main(tmp)
