import glob
import json
import os
import subprocess
import sys
import sysconfig
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def build(tmp):
    src = glob.glob(os.path.join(HERE, "*.java"))
    if src:
        javac = os.path.join(os.environ["JAVA_HOME"], "bin", "javac")
        subprocess.run([javac, "-d", tmp] + src, check=True)


def child(tmp, case, *args, timeout=45):
    """Run one case in its own process.  Returns (exit status, result dict)."""
    cmd = [sys.executable, os.path.abspath(__file__), "--child", tmp, case] + list(args)
    try:
        p = subprocess.run(cmd, cwd=tmp, timeout=timeout, text=True,
                           errors="backslashreplace",
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.TimeoutExpired:
        return "HANG", {}
    out = {}
    for line in p.stdout.splitlines():
        if line.startswith("RESULT "):
            out = json.loads(line[7:])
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
        return repr(f())
    except BaseException as ex:
        return "raised %s: %s" % (type(ex).__name__, str(ex)[:200])


found = []


def part(name, reproduced, control_ok=True):
    if not control_ok:
        print("%s: NOT SHOWN (the control failed)" % name)
        return
    found.append(reproduced)
    print("%s: %s" % (name, "REPRODUCED" if reproduced else "NOT REPRODUCED"))


def start(tmp, *jvmargs, **kw):
    import ctypes
    if sys.platform == "linux":
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
    import jpype
    import jpype.types
    jpype.startJVM(*jvmargs, classpath=[tmp], **kw)
    return jpype


def run():
    if sys.argv[1:2] == ["--child"]:
        tmp, case = sys.argv[2], sys.argv[3]
        globals_ = sys.modules["__main__"].__dict__
        globals_["case_" + case](tmp, *sys.argv[4:])
        return
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
        sys.modules["__main__"].main(tmp)
    sys.exit(1 if any(found) else 0)


def case_exit(tmp, destroy):
    # The report of a crashing JVM must not leave files behind.
    jpype = start(tmp, "-XX:-CreateCoredumpOnCrash", "-XX:+DisplayVMOutputToStdout")
    import jpype.config
    jpype.config.destroy_jvm = destroy == "1"
    jpype.shutdownJVM()
    result(value="shut down")


def faults(tmp, destroy, gil, runs=10):
    """How many of the runs end with a crash report or a nonzero status."""
    env = dict(os.environ)
    if sysconfig.get_config_var("Py_GIL_DISABLED"):
        env["PYTHON_GIL"] = gil
    count = 0
    for _ in range(runs):
        p = subprocess.run([sys.executable, os.path.abspath(__file__),
                            "--child", tmp, "exit", destroy],
                           cwd=tmp, env=env, timeout=60, text=True,
                           errors="backslashreplace",
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        # The main thread may exit first, so the status can be 0 although the
        # JVM has already begun to report the crash.
        if p.returncode != 0 or "SIGSEGV" in p.stdout:
            count += 1
    return count


def main(tmp):
    for gil in ("1", "0"):
        control = faults(tmp, "1", gil)
        case = faults(tmp, "0", gil)
        print("    PYTHON_GIL=%s: destroy_jvm=False %d of 10, destroy_jvm=True %d of 10"
              % (gil, case, control))
        part("crash at exit with destroy_jvm=False, PYTHON_GIL=%s" % gil,
             case > 0, control == 0)


if __name__ == "__main__":
    run()
