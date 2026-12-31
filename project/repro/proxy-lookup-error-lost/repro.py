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


class Forward:
    """Forwards every method to `impl`; `err` stands for a failure to reach it."""

    def __init__(self, err):
        self.err = err

    def __getattr__(self, name):
        if self.err is not None:
            raise self.err("my own message")
        return lambda: 42


def java_outcome(f):
    import jpype
    try:
        return "ok %d" % f(), False
    except jpype.JException as ex:
        cause = str(ex.getCause())
        return "%s cause=%s" % (type(ex).__name__, cause), "my own message" in str(ex) + cause
    except BaseException as ex:
        return type(ex).__name__, "my own message" in str(ex)


def case_go(tmp, what, name):
    import jpype
    jpype.startJVM(classpath=[tmp])
    Greeter = jpype.JClass("Greeter")
    err = ERRORS[name]

    def make(e):
        if what in ("required", "default"):
            return jpype.JProxy(Greeter, inst=Forward(e))
        if what == "property":
            class Lazy:
                @property
                def required(self):
                    if e is not None:
                        raise e("my own message")
                    return lambda: 42
            return jpype.JProxy(Greeter, inst=Lazy())

        @jpype.JImplements(Greeter)
        class Half(Forward):
            @jpype.JOverride
            def required(self):
                return 1
        return Half(e)

    method = "answer" if what in ("default", "implements") else "required"

    def call(e):
        return getattr(jpype.JObject(make(e), Greeter), method)()

    def body():
        def required():
            raise err("my own message")
        return jpype.JObject(jpype.JProxy(Greeter, dict={"required": required}), Greeter).required()

    if what == "body":
        out, kept = java_outcome(body)
        result(method_body_raises=out, error_reached_caller=kept)
        return
    if what == "getattr":
        try:
            getattr(Forward(err), "answer", None)
            result(error_reached_caller=False)
        except err:
            result(error_reached_caller=True)
        return
    good, _ = java_outcome(lambda: call(None))
    bad, kept = java_outcome(lambda: call(err))
    result(working_lookup=good, raising_lookup=bad, error_reached_caller=kept)


def main(tmp):
    labels = [("required", "JProxy(inst=) with __getattr__, abstract method"),
              ("property", "JProxy(inst=) with a property, abstract method"),
              ("default", "JProxy(inst=) with __getattr__, method with a default"),
              ("implements", "@JImplements with __getattr__, method with a default")]
    for name in ERRORS:
        controls = True
        for what in ("body", "getattr"):
            print("  control: %s, %s" % (what, name))
            _, out = child(tmp, "go", what, name)
            controls = controls and out.get("error_reached_caller") is True
        for what, label in labels:
            print("  %s, %s" % (label, name))
            _, out = child(tmp, "go", what, name)
            bad = out.get("raising_lookup", "")
            wrong = "NoSuchMethodError" in bad if what in ("required", "property") else bad == "ok 7"
            part("%s loses %s" % (label, name),
                 wrong and out.get("error_reached_caller") is False,
                 controls and out.get("working_lookup") == "ok 42")


if __name__ == "__main__":
    run()
