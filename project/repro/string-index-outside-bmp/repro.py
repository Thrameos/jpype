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


@case
def all_(tmp):
    import jpype
    jpype.startJVM()
    text = "a\U0001F600b"
    s = jpype.JString(text)

    def show(x):
        return [hex(ord(c)) for c in str(x)]
    out = {}
    for label, obj in (("java", s), ("python", text)):
        out[label] = {
            "len": attempt(lambda: len(obj)),
            "s[1]": attempt(lambda: show(obj[1])),
            "s[1:2]": attempt(lambda: show(obj[1:2])),
            "s[3]": attempt(lambda: show(obj[3])),
            "s[-1]": attempt(lambda: show(obj[-1])),
            "s[-1:]": attempt(lambda: show(obj[-1:])),
            "iter": attempt(lambda: [show(c) for c in obj]),
        }
    return out


def main(tmp):
    got = child(tmp, "all_")
    if "died" in got:
        print(got)
        return
    j, p = got["java"], got["python"]
    for k in j:
        print("  %-7s java: %-40s python: %s" % (k, j[k], p[k]))
    part("s[1] differs from s[1:2]", j["s[1]"] != j["s[1:2]"], p["s[1]"] == p["s[1:2]"],
         "java %s vs %s" % (j["s[1]"], j["s[1:2]"]))
    part("len is not Python's", j["len"] != p["len"], p["len"] == "ok 3",
         "java %s python %s" % (j["len"][3:], p["len"][3:]))


if __name__ == "__main__":
    run(main)
