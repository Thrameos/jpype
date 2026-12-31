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


CALLS = {
    "JObject('a')": lambda j: j.JObject("a"),
    "JObject(v='a')": lambda j: j.JObject(v="a"),
    "JObject(value='a')": lambda j: j.JObject(value="a"),
    "JObject(5, type=JInt)": lambda j: j.JObject(5, type=j.JInt),
    "JObject(5, tp=JInt)": lambda j: j.JObject(5, tp=j.JInt),
    "JObject(5, JInt)": lambda j: j.JObject(5, j.JInt),
}


@case
def all_(tmp):
    import jpype
    jpype.startJVM()

    def show(fn):
        def go():
            r = fn(jpype)
            return "%s %r" % (r.getClass().getName(), str(r.toString())[:30])
        return attempt(go)
    return {k: show(v) for k, v in CALLS.items()}


def main(tmp):
    got = child(tmp, "all_")
    if "died" in got:
        print(got)
        return
    for k, v in got.items():
        print("  %-24s %s" % (k, v))
    pos = got["JObject('a')"]
    part("v= ignored", got["JObject(v='a')"] != pos, pos.startswith("ok java.lang.String"),
         got["JObject(v='a')"])
    part("documented value=", got["JObject(value='a')"] != pos, pos.startswith("ok java.lang.String"),
         got["JObject(value='a')"])
    part("documented type=", got["JObject(5, type=JInt)"] != got["JObject(5, JInt)"],
         got["JObject(5, JInt)"].startswith("ok"), got["JObject(5, type=JInt)"])


if __name__ == "__main__":
    run(main)
