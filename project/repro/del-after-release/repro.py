import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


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


def run_child(tmp):
    import gc
    import jpype
    jpype.startJVM()
    Builder = jpype.JClass("java.lang.StringBuilder")
    seen = []

    class Holder:
        def __init__(self):
            self.me = self          # only the collector can free it

        def __del__(self):
            got = []
            for use in [lambda: str(self.value), lambda: self.value.length()]:
                try:
                    got.append(str(use()))
                except Exception as e:
                    got.append(type(e).__name__)
            seen.append("|".join(got))

    gc.disable()
    # Java object made before the Python object
    value = Builder("text")
    holder = Holder()
    holder.value = value
    del holder, value
    gc.collect()
    # Control: Java object made after the Python object
    holder = Holder()
    holder.value = Builder("text")
    del holder
    gc.collect()
    for name, got in zip(["case", "control"], seen):
        print("%s %s" % (name, got))


def main(tmp):
    rc, out = child(tmp)
    print("in __del__, str(obj)|obj.length():")
    print("\n".join(out))
    d = dict(x.split(" ", 1) for x in out)
    report(rc != 0 or d.get("case") != "text|4", d.get("control") == "text|4")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        run_child(sys.argv[2], *sys.argv[3:])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            main(tmp)
