"""addClassPath after start: a JDBC driver in a class folder.

Run: python repro.py        (JAVA_HOME set)
Exit code 1: reproduced, 0: not reproduced, 2: not shown (a control failed).
"""
import ctypes
import os
import subprocess
import sys
import tempfile

DRIVER = """package drv;
import java.sql.*;
public class ReproDriver implements Driver {
  static {
    try { DriverManager.registerDriver(new ReproDriver()); }
    catch (SQLException ex) { throw new RuntimeException(ex); }
  }
  public Connection connect(String url, java.util.Properties p) {
    if (!acceptsURL(url)) return null;
    return (Connection) java.lang.reflect.Proxy.newProxyInstance(
        ReproDriver.class.getClassLoader(), new Class<?>[] {Connection.class},
        (o, m, a) -> m.getName().equals("toString") ? "repro connection" : null);
  }
  public boolean acceptsURL(String url) { return url.startsWith("jdbc:repro:"); }
  public DriverPropertyInfo[] getPropertyInfo(String u, java.util.Properties p) {
    return new DriverPropertyInfo[0];
  }
  public int getMajorVersion() { return 1; }
  public int getMinorVersion() { return 0; }
  public boolean jdbcCompliant() { return false; }
  public java.util.logging.Logger getParentLogger() { return null; }
}
"""


def build(tmp):
    home = os.environ["JAVA_HOME"]
    src = os.path.join(tmp, "ReproDriver.java")
    out = os.path.join(tmp, "classes")
    services = os.path.join(out, "META-INF", "services")
    os.makedirs(services)
    with open(src, "w") as f:
        f.write(DRIVER)
    subprocess.check_call([os.path.join(home, "bin", "javac"), "-d", out, src])
    with open(os.path.join(services, "java.sql.Driver"), "w") as f:
        f.write("drv.ReproDriver\n")
    subprocess.check_call([os.path.join(home, "bin", "jar"), "cf",
                           os.path.join(tmp, "drv.jar"), "-C", out, "."])


def child(order, what, tmp):
    import jpype
    path = os.path.join(tmp, what)
    if order == "at-start":
        jpype.startJVM(classpath=[path])
    else:
        jpype.startJVM()
    manager = jpype.JClass("java.sql.DriverManager")
    if order == "used-then-added":
        list(manager.getDrivers())
        jpype.addClassPath(path)
    elif order == "added-then-used":
        jpype.addClassPath(path)
    for label, call in (
            ("getConnection", lambda: manager.getConnection("jdbc:repro:")),
            ("JClass", lambda: jpype.JClass("drv.ReproDriver")),
            ("after-JClass", lambda: manager.getConnection("jdbc:repro:"))):
        try:
            call()
            print("RESULT", label, "ok", flush=True)
        except Exception as ex:
            print("RESULT", label, "%s: %s" % (type(ex).__name__, str(ex)[:90]), flush=True)


def run(order, what, tmp):
    p = subprocess.run([sys.executable, os.path.abspath(__file__), order, what, tmp],
                       capture_output=True, text=True, timeout=120, cwd=tmp)
    got = [l[7:] for l in p.stdout.splitlines() if l.startswith("RESULT ")]
    return got or ["failed (exit %s) %s" % (p.returncode, p.stderr[-300:])]


def main():
    import jpype
    print("JPype", jpype.__version__)
    cases = (("used-then-added", "classes", False),
             ("used-then-added", "drv.jar", True),
             ("added-then-used", "classes", False),
             ("added-then-used", "drv.jar", True),
             ("at-start", "classes", True))
    wrong, control_bad = [], []
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
        for order, what, control in cases:
            results = run(order, what, tmp)
            print("%s / %s%s" % (order, what, " (control)" if control else ""))
            for r in results:
                print("    " + r)
            if control and "getConnection ok" not in results:
                control_bad.append((order, what))
            if not control:
                if "getConnection ok" not in results and "after-JClass ok" in results:
                    wrong.append("%s / %s" % (order, what))
    if control_bad:
        print("NOT SHOWN: control failed", control_bad)
        return 2
    print("REPRODUCED: %s" % "; ".join(wrong) if wrong else "NOT REPRODUCED")
    return 1 if wrong else 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.platform.startswith("linux"):
            ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)
        child(*sys.argv[1:4])
    else:
        sys.exit(main())
