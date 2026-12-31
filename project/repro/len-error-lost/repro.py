import glob
import json
import os
import subprocess
import sys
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


ERRORS = {"KeyboardInterrupt": KeyboardInterrupt, "MemoryError": MemoryError,
          "ValueError": ValueError}


class Seq:
    """A sequence of 1, 2, 3.  `fails` is how often __len__ raises `err` first."""

    def __init__(self, err=None, fails=0):
        self.err, self.fails = err, fails

    def __len__(self):
        if self.fails:
            self.fails -= 1
            raise self.err("my own message")
        return 3

    def __getitem__(self, i):
        return (1, 2, 3)[i]


def outcome(f):
    try:
        return "ok %r" % (f(),), False
    except BaseException as ex:
        chain = "%r %r %r" % (ex, ex.__cause__, ex.__context__)
        return "%s: %s" % (type(ex).__name__, str(ex).splitlines()[0][:90]), "my own message" in chain


def case_go(tmp, what, name):
    import jpype
    jpype.startJVM(classpath=[tmp])
    T = jpype.JClass("Target")
    ints = jpype.JArray(jpype.JInt)

    def assign(x):
        a = ints(3)
        a[:] = x
        return list(a)

    ops = {"call": lambda x: T.sum(x),
           "new": lambda x: T(x).total,
           "cast": lambda x: list(jpype.JObject(x, ints)),
           "overload": lambda x: str(T.which(x)),
           "ctor": lambda x: list(ints(x)),
           "slice": assign,
           "bytes": bytes,
           "sorted": sorted}
    err = ERRORS[name]
    good, _ = outcome(lambda: ops[what](Seq()))
    bad, kept = outcome(lambda: ops[what](Seq(err, 1 if what == "overload" else 10**6)))
    result(working_len=good, raising_len=bad, error_reached_caller=kept)


def main(tmp):
    labels = [("call", "method call with an int[] parameter"),
              ("new", "constructor with an int[] parameter"),
              ("cast", "JObject(x, JArray(JInt))")]
    for name in ERRORS:
        controls = True
        for what in ("ctor", "slice", "bytes", "sorted"):
            print("  control: %s, %s" % (what, name))
            _, out = child(tmp, "go", what, name)
            controls = controls and out.get("error_reached_caller") is True
        for what, label in labels:
            print("  %s, %s" % (label, name))
            _, out = child(tmp, "go", what, name)
            part("%s loses %s" % (label, name),
                 out.get("error_reached_caller") is False and out.get("raising_len", "").startswith("TypeError"),
                 controls and out.get("working_len", "").startswith("ok"))
        print("  __len__ raises once, overloads which(int[]) and which(double[]), %s" % name)
        _, out = child(tmp, "go", "overload", name)
        part("the call goes on with another overload after %s" % name,
             out.get("raising_len", "").startswith("ok"),
             controls and out.get("working_len", "").startswith("TypeError"))


if __name__ == "__main__":
    run()
