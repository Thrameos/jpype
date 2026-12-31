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


def run_child(tmp, kind, holds):
    import gc
    import weakref
    import jpype
    jpype.startJVM()

    def make():
        if kind == "plain":
            class C:
                def run(self):
                    pass
        else:
            from jpype import JImplements, JOverride

            @JImplements("java.lang.Runnable", deferred=(kind == "deferred"))
            class C:
                @JOverride
                def run(self):
                    pass
        inst = C()
        if holds == "self":
            C.inst = inst
        return weakref.ref(C), weakref.ref(inst)

    refs = [make() for _ in range(50)]
    for _ in range(5):
        gc.collect()
        jpype.JClass("java.lang.System").gc()
    print("classes alive %d of 50" % sum(c() is not None for c, i in refs))
    print("instances alive %d of 50" % sum(i() is not None for c, i in refs))


def main(tmp):
    res = {}
    for kind in ["plain", "jimplements", "deferred"]:
        for holds in ["self", "none"]:
            rc, out = child(tmp, kind, holds)
            show("%s, class holds instance: %s" % (kind, holds), rc, out)
            res[kind, holds] = out
    ok = ["classes alive 0 of 50", "instances alive 0 of 50"]
    control = res["plain", "self"][-2:] == ok
    bad = any(res[k, "self"][-2:] != ok for k in ["jimplements", "deferred"])
    report(bad, control)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        run_child(sys.argv[2], *sys.argv[3:])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            main(tmp)
