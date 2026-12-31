"""addClassPath after start: a JDBC driver jar before the jar it needs.

Run: python repro.py        (JAVA_HOME set)
Exit code 1: reproduced, 0: not reproduced, 2: not shown.
"""
import os
import subprocess
import sys
import tempfile

DEP = """package dep;
public class Helper {
  public static String name() { return "jdbc:repro:"; }
}
"""

# Uses the dependency in its static initializer
STATIC_USE = """package drv;
import java.sql.*;
public class ReproDriver implements Driver {
  static final String PREFIX = dep.Helper.name();
  static {
    try { DriverManager.registerDriver(new ReproDriver()); }
    catch (SQLException ex) { throw new RuntimeException(ex); }
  }
%s
}
"""

# Extends a class of the dependency
BASE = """package dep;
public class Helper {
  public static String name() { return "jdbc:repro:"; }
  public static class Base {}
}
"""
SUPER_USE = """package drv;
import java.sql.*;
public class ReproDriver extends dep.Helper.Base implements Driver {
  static final String PREFIX = "jdbc:repro:";
  static {
    try { DriverManager.registerDriver(new ReproDriver()); }
    catch (SQLException ex) { throw new RuntimeException(ex); }
  }
%s
}
"""

BODY = """
  public Connection connect(String url, java.util.Properties p) {
    if (!acceptsURL(url)) return null;
    return (Connection) java.lang.reflect.Proxy.newProxyInstance(
        ReproDriver.class.getClassLoader(), new Class<?>[] {Connection.class},
        (o, m, a) -> m.getName().equals("toString") ? "repro connection" : null);
  }
  public boolean acceptsURL(String url) { return url.startsWith(PREFIX); }
  public DriverPropertyInfo[] getPropertyInfo(String u, java.util.Properties p) {
    return new DriverPropertyInfo[0];
  }
  public int getMajorVersion() { return 1; }
  public int getMinorVersion() { return 0; }
  public boolean jdbcCompliant() { return false; }
  public java.util.logging.Logger getParentLogger() { return null; }
"""


def build(tmp, dep_source, driver_source):
    home = os.environ["JAVA_HOME"]
    jar = os.path.join(home, "bin", "jar")
    src = os.path.join(tmp, "src")
    out = os.path.join(tmp, "out")
    services = os.path.join(out, "META-INF", "services")
    for d in (os.path.join(src, "dep"), os.path.join(src, "drv"), services):
        os.makedirs(d)
    files = [os.path.join(src, "dep", "Helper.java"),
             os.path.join(src, "drv", "ReproDriver.java")]
    for path, text in zip(files, (dep_source, driver_source % BODY)):
        with open(path, "w") as f:
            f.write(text)
    subprocess.check_call([os.path.join(home, "bin", "javac"), "-d", out] + files)
    with open(os.path.join(services, "java.sql.Driver"), "w") as f:
        f.write("drv.ReproDriver\n")
    subprocess.check_call([jar, "cf", os.path.join(tmp, "dep.jar"), "-C", out, "dep"])
    subprocess.check_call([jar, "cf", os.path.join(tmp, "drv.jar"), "-C", out, "drv",
                           "-C", out, "META-INF"])


def child(order, tmp):
    import jpype
    if order == "at-start":
        jpype.startJVM(classpath=[os.path.join(tmp, "drv.jar"), os.path.join(tmp, "dep.jar")])
    else:
        jpype.startJVM()
        for name in order.split(","):
            jpype.addClassPath(os.path.join(tmp, name + ".jar"))
    for label, call in (
            ("getConnection", lambda: jpype.java.sql.DriverManager.getConnection("jdbc:repro:")),
            ("JClass", lambda: jpype.JClass("drv.ReproDriver")),
            ("getConnection-after-JClass",
             lambda: jpype.java.sql.DriverManager.getConnection("jdbc:repro:"))):
        try:
            call()
            print("RESULT", label, "ok", flush=True)
        except Exception as ex:
            print("RESULT", label, "%s: %s" % (type(ex).__name__, str(ex)[:90]), flush=True)


def run(order, tmp):
    p = subprocess.run([sys.executable, os.path.abspath(__file__), order, tmp],
                       capture_output=True, text=True, timeout=120, cwd=tmp)
    got = [l[7:] for l in p.stdout.splitlines() if l.startswith("RESULT ")]
    return got or ["failed (exit %s) %s" % (p.returncode, p.stderr[-300:])]


def usable(results):
    return "getConnection-after-JClass ok" in results


def main():
    import jpype
    print("JPype", jpype.__version__)
    wrong, control_bad = [], []
    for label, dep_source, driver_source in (
            ("static initializer uses dependency", DEP, STATIC_USE),
            ("superclass is in dependency", BASE, SUPER_USE)):
        with tempfile.TemporaryDirectory() as tmp:
            build(tmp, dep_source, driver_source)
            for order, control in (("drv,dep", False), ("dep,drv", True), ("at-start", True)):
                results = run(order, tmp)
                print("%s / %s%s" % (label, order, " (control)" if control else ""))
                for r in results:
                    print("    " + r)
                if control and not usable(results):
                    control_bad.append((label, order))
                if not control and not usable(results):
                    wrong.append(label)
    if control_bad:
        print("NOT SHOWN: control failed", control_bad)
        return 2
    print("REPRODUCED: %s" % "; ".join(wrong) if wrong else "NOT REPRODUCED")
    return 1 if wrong else 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        child(sys.argv[1], sys.argv[2])
    else:
        sys.exit(main())
