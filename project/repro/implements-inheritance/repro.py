import glob
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = {}
PARTS = []


def case(fn):
    CASES[fn.__name__] = fn
    return fn


def jdk(tool):
    return os.path.join(os.environ["JAVA_HOME"], "bin", tool)


def javac(out, files=None):
    files = files or glob.glob(os.path.join(HERE, "**", "*.java"), recursive=True)
    subprocess.run([jdk("javac"), "-d", out] + files, check=True)


def child(tmp, name, *args, timeout=60):
    """Run one case in its own process and return what it printed as JSON."""
    cmd = [sys.executable, os.path.abspath(__file__), "--child", tmp, name]
    try:
        p = subprocess.run(cmd + list(args), cwd=tmp, timeout=timeout, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.TimeoutExpired:
        return {"died": "HANG"}
    for line in p.stdout.splitlines():
        if line.startswith("RESULT "):
            return json.loads(line[7:])
    return {"died": "exit %s %s" % (p.returncode, p.stderr.strip()[-300:])}


def attempt(fn):
    """'ok <value>' or 'error <type>: <first line of the message>'."""
    try:
        value = fn()
    except BaseException as ex:
        text = str(ex).strip().split("\n")[0]
        return "error %s: %s" % (type(ex).__name__, text[:120])
    return "ok %s" % (str(value)[:200],)


def part(name, reproduced, control_ok, seen):
    if not control_ok:
        word = "NOT SHOWN (the control failed)"
    else:
        word = "REPRODUCED" if reproduced else "NOT REPRODUCED"
    PARTS.append(control_ok and reproduced)
    print("%-28s %s | %s" % (name, word, seen))


def run(main):
    if sys.argv[1:2] == ["--child"]:
        result = CASES[sys.argv[3]](sys.argv[2], *sys.argv[4:])
        print("\nRESULT " + json.dumps(result))
        return
    with tempfile.TemporaryDirectory() as tmp:
        main(tmp)
    sys.exit(1 if any(PARTS) else 0)


RUNNABLE = "java.lang.Runnable"
CALLABLE = "java.util.concurrent.Callable"


@case
def base(tmp, kind):
    import jpype
    from jpype import JImplements, JOverride
    jpype.startJVM()
    ran = []

    def declare():
        if kind == "own method":
            @JImplements(RUNNABLE)
            class Child:
                @JOverride
                def run(self):
                    ran.append(1)
        else:
            if kind == "plain base, marked":
                class Base:
                    @JOverride
                    def run(self):
                        ran.append(1)
            elif kind == "plain base, unmarked":
                class Base:
                    def run(self):
                        ran.append(1)
            else:
                @JImplements(RUNNABLE)
                class Base:
                    @JOverride
                    def run(self):
                        ran.append(1)

            if kind == "proxy base, not decorated":
                class Child(Base):
                    pass
            else:
                @JImplements(RUNNABLE)
                class Child(Base):
                    pass
        t = jpype.JClass("java.lang.Thread")(Child())
        t.start()
        t.join()
        return "ran %d" % len(ran)
    return attempt(declare)


@case
def parent(tmp, deferred, first):
    import jpype
    from jpype import JImplements, JOverride
    deferred = deferred == "deferred"
    if not deferred:
        jpype.startJVM()

    @JImplements(RUNNABLE, deferred=deferred)
    class Parent:
        @JOverride
        def run(self):
            pass

    @JImplements(CALLABLE, deferred=deferred)
    class Child(Parent):
        @JOverride
        def call(self):
            return "c"

    if deferred:
        jpype.startJVM()

    def has(obj):
        ref = jpype.JObject(obj, jpype.JClass("java.lang.Object"))
        return [n.split(".")[-1] for n in (RUNNABLE, CALLABLE)
                if jpype.JClass(n).class_.isInstance(ref)]

    made = {}
    for who in (first, "child" if first == "parent" else "parent"):
        cls = Parent if who == "parent" else Child
        made[who] = attempt(lambda: ",".join(has(cls())))
    return made


def main(tmp):
    kinds = ["own method", "plain base, marked", "plain base, unmarked", "proxy base",
             "proxy base, not decorated"]
    got = {k: str(child(tmp, "base", k)) for k in kinds}
    for k, v in got.items():
        print("  %-28s %s" % (k, v))
    for k in kinds[1:]:
        part("a " + k, not got[k].startswith("ok ran 1"), got["own method"] == "ok ran 1", got[k][:90])
    res = {(d, f): child(tmp, "parent", d, f) for d in ("deferred", "immediate")
           for f in ("parent", "child")}
    for k, v in res.items():
        print("  %-10s %-6s first %s" % (k[0], k[1], v))
    for f in ("parent", "child"):
        control = res[("immediate", f)].get("child", "")
        seen = res[("deferred", f)].get("child", str(res[("deferred", f)]))
        part("b deferred, %s made first" % f, seen != control,
             control.startswith("ok") and "Callable" in control,
             "child has [%s], not deferred has [%s]" % (seen[3:], control[3:]))


if __name__ == "__main__":
    run(main)
