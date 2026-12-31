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


CASES = [b"a\xffbcdef", b"\xffabc", b"ab\x80cd", b"abc\xc3", b"\xed\xa0\x80", b"\xc0\xaf"]
CONTROLS = [b"abcdef", "h\u00e9llo".encode(), b"a\x00b"]


def run_child(tmp):
    import jpype
    jpype.startJVM(classpath=[tmp])
    Source = jpype.JClass("Source")
    for kind, values in [("case", CASES), ("control", CONTROLS)]:
        for v in values:
            try:
                got = str(Source.identity(v))
            except Exception as e:
                got, state = type(e).__name__, "error"
            else:
                try:
                    state = "ok" if got == v.decode("utf-8") else "WRONG"
                except UnicodeDecodeError:
                    state = "WRONG"
            print("%-7s %-5s %r -> Java got %r" % (kind, state, v, got))


def main(tmp):
    rc, out = child(tmp)
    print("\n".join(out))
    control = rc == 0 and all(x.split()[1] == "ok" for x in out if x.startswith("control"))
    report(any(x.split()[1] == "WRONG" for x in out if x.startswith("case")), control)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        run_child(sys.argv[2], *sys.argv[3:])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            build(tmp)
            main(tmp)
