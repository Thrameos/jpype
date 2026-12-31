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


SIZE = 1000000


def run_child(tmp):
    import time
    import jpype
    jpype.startJVM(classpath=[tmp])
    Source = jpype.JClass("Source")
    array = jpype.JArray(jpype.JInt)(SIZE)
    last = SIZE - 1

    class Values:
        """Two values.  A Java thread writes while the second one is read."""
        def __len__(self):
            return 2

        def __getitem__(self, i):
            if i >= 2:
                raise IndexError
            if i == 1:
                Source.writeInThread(array, last, 99)
            return 1

    # Forced order
    array[0:2] = Values()
    print("forced slice %d" % Source.read(array, last))
    Source.writeInThread(array, last, 0)
    values = Values()
    array[0] = values[0]
    array[1] = values[1]
    print("forced element %d" % Source.read(array, last))

    # Free running
    def bySlice():
        array[0:2] = [1, 2]

    def byElement():
        array[0] = 1
        array[1] = 2

    for name, assign in [("slice", bySlice), ("element", byElement)]:
        Source.start(array, last)
        time.sleep(0.05)
        end = time.time() + 2
        while time.time() < end:
            assign()
        lost = Source.finish()
        print("race %s lost %d of %d" % (name, lost, Source.writes))


def main(tmp):
    rc, out = child(tmp)
    print("\n".join(out))
    d = {tuple(x.split()[:2]): x.split()[2:] for x in out}
    control = (rc == 0 and d[("forced", "element")] == ["99"]
               and d[("race", "element")][1] == "0")
    report(rc == 0 and (d[("forced", "slice")] != ["99"] or d[("race", "slice")][1] != "0"),
           control)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        run_child(sys.argv[2], *sys.argv[3:])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            build(tmp)
            main(tmp)
