import glob
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def javac(tmp, *sources):
    exe = os.path.join(os.environ["JAVA_HOME"], "bin", "javac")
    subprocess.run([exe, "-d", tmp] + list(sources), check=True)


def child(tmp, *args, env=None, timeout=60):
    """Run one case in its own process.  Returns (exit status, output lines)."""
    cmd = [sys.executable, "-u", os.path.abspath(__file__), "--child", tmp] + list(args)
    try:
        p = subprocess.run(cmd, cwd=tmp, timeout=timeout, text=True, env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except subprocess.TimeoutExpired:
        return "HANG", []
    return p.returncode, p.stdout.splitlines()


def show(title, rc, out):
    print("%s: exit=%s" % (title, rc))
    for line in out:
        print("    " + line)


def report(reproduced, control_ok):
    if not control_ok:
        print("NOT REPRODUCED (the control failed, so nothing is shown)")
        sys.exit(0)
    print("REPRODUCED" if reproduced else "NOT REPRODUCED")
    sys.exit(1 if reproduced else 0)


def attempt(label, fn):
    try:
        print("%s -> %r" % (label, fn()))
    except BaseException as ex:
        print("%s -> raised %s: %s" % (label, type(ex).__name__,
                                       str(ex).split("\n")[0][:150]))


TICKS = 1700000000  # 2023-11-14 22:13:20 UTC


def run_child(tmp, jvmzone):
    import jpype
    jpype.startJVM("-Duser.timezone=" + jvmzone)
    import jpype.dbapi2 as db
    for name, fn in [("Timestamp", db.TimestampFromTicks), ("Time", db.TimeFromTicks),
                     ("Date", db.DateFromTicks)]:
        v = fn(TICKS)
        print("%sFromTicks getTime=%d str=%s" % (name, v.getTime(), v))
    print("control java.sql.Timestamp(millis) getTime=%d"
          % jpype.JClass("java.sql.Timestamp")(TICKS * 1000).getTime())
    print("fraction: TimestampFromTicks(t+0.5) getTime=%d"
          % db.TimestampFromTicks(TICKS + 0.5).getTime())


def get(out, prefix):
    for line in out:
        if line.startswith(prefix):
            return int(line.split("getTime=")[1].split()[0])
    return None


def main(tmp):
    bad = False
    control = True
    zones = [("UTC", "UTC", True),
             ("America/New_York", "America/New_York", True),
             ("America/New_York", "UTC", False),
             ("UTC", "America/New_York", False),
             ("Asia/Tokyo", "America/New_York", False)]
    for py, jvm, same in zones:
        env = dict(os.environ, TZ=py)
        rc, out = child(tmp, jvm, env=env)
        show("Python TZ=%s, JVM %s" % (py, jvm), rc, out)
        got = get(out, "TimestampFromTicks")
        if got is None:
            control = False
            continue
        off = (got - TICKS * 1000) / 3600000.0
        print("    TimestampFromTicks off by %g hours" % off)
        control = control and get(out, "control") == TICKS * 1000
        if same:
            control = control and off == 0
        else:
            bad = bad or off != 0
    report(bad, control)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        run_child(sys.argv[2], *sys.argv[3:])
    else:
        with tempfile.TemporaryDirectory() as tmp:
            main(tmp)
