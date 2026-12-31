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


USES = ["Extends", "Implements", "Hidden"]


def run_child(tmp, name):
    import jpype
    jpype.startJVM(classpath=[tmp])
    try:
        cls = jpype.JClass(name)
        print("JClass ok")
        print("hello:", cls.hello())
        cls()
        cls.Good()
        print("OK")
    except BaseException as ex:
        print("raised %s: %s" % (type(ex).__name__, ex))
        sys.exit(2)


def main(tmp):
    lib = os.path.join(tmp, "lib")
    app = os.path.join(tmp, "app")
    full = os.path.join(tmp, "full")
    src = lambda n: os.path.join(HERE, n)
    names = ["Extends.java", "Implements.java", "Hidden.java", "Plain.java",
             "Main.java"]
    javac(lib, src("Base.java"), src("Iface.java"))
    exe = os.path.join(os.environ["JAVA_HOME"], "bin", "javac")
    subprocess.run([exe, "-cp", lib, "-d", app] + [src(n) for n in names], check=True)
    javac(full, *[src(n) for n in names + ["Base.java", "Iface.java"]])

    java = os.path.join(os.environ["JAVA_HOME"], "bin", "java")
    p = subprocess.run([java, "-cp", app, "Main"], capture_output=True, text=True,
                       timeout=60)
    show("plain Java, library absent", p.returncode, (p.stdout + p.stderr).splitlines())
    control = p.returncode == 0

    bad = False
    for name in USES:
        rc, out = child(app, name)
        show("Python, %s, library absent" % name, rc, out)
        bad = bad or rc != 0
    for label, path, name in [("no such nested class", app, "Plain")] + \
            [("library present", full, n) for n in USES]:
        rc, out = child(path, name)
        show("control, %s, %s" % (name, label), rc, out)
        control = control and rc == 0
    report(bad, control)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        run_child(sys.argv[2], *sys.argv[3:])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            main(tmp)
