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
KINDS = {"boolean": "JBoolean", "byte": "JByte", "short": "JShort", "int": "JInt",
         "long": "JLong", "float": "JFloat", "double": "JDouble"}


class Data:
    """The buffer holds 1, 1, 1.  The sequence methods give 0, 0, 0."""

    def __init__(self, err=None):
        self.err = err
        self.asked = 0

    def __buffer__(self, flags):
        import array
        self.asked += 1
        if self.err is not None:
            raise self.err("my own message")
        return memoryview(array.array("i", [1, 1, 1]))

    def __len__(self):
        return 3

    def __getitem__(self, i):
        return (0, 0, 0)[i]


def outcome(f):
    try:
        return "ok %s" % (f(),), False
    except BaseException as ex:
        chain = "%r %r %r" % (ex, ex.__cause__, ex.__context__)
        return "%s: %s" % (type(ex).__name__, str(ex).splitlines()[0][:90]), "my own message" in chain


def case_go(tmp, what, kind, name):
    import jpype
    jpype.startJVM(classpath=[tmp])
    T = jpype.JClass("Target")
    array_type = jpype.JArray(getattr(jpype, KINDS[kind]))

    def assign(x):
        a = array_type(3)
        a[:] = x
        return [int(v) for v in a]

    ops = {"slice": assign,
           "ctor": lambda x: [int(v) for v in array_type(x)],
           "call": lambda x: T.sum(x),
           "bytes": lambda x: list(bytes(x)),
           "memoryview": lambda x: memoryview(x).tolist()}
    err = ERRORS[name]
    good, _ = outcome(lambda: ops[what](Data()))
    data = Data(err)
    bad, kept = outcome(lambda: ops[what](data))
    result(working_buffer=good, raising_buffer=bad, buffer_asked=data.asked, error_reached_caller=kept)


def main(tmp):
    if sys.version_info < (3, 12):
        print("NOT SHOWN: __buffer__ needs Python 3.12")
        return
    for name in ERRORS:
        controls = True
        for what in ("bytes", "memoryview"):
            print("  control: plain %s, %s" % (what, name))
            _, out = child(tmp, "go", what, "int", name)
            controls = controls and out.get("error_reached_caller") is True
        cases = [(op, kind) for kind in KINDS for op in ("slice", "ctor")] + [("call", "int")]
        for what, kind in cases:
            label = {"slice": "slice assignment to %s[]", "ctor": "JArray of %s from the object",
                     "call": "method call with an %s[] parameter"}[what] % kind
            print("  %s, %s" % (label, name))
            _, out = child(tmp, "go", what, kind, name)
            part("%s loses %s" % (label, name),
                 out.get("raising_buffer", "").startswith("ok") and out.get("buffer_asked", 0) > 0,
                 controls and out.get("working_buffer", "").startswith("ok"))


if __name__ == "__main__":
    run()
