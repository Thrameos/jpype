# *****************************************************************************
#   Licensed under the Apache License, Version 2.0 (the "License");
#   you may not use this file except in compliance with the License.
#   You may obtain a copy of the License at
#
#       http://www.apache.org/licenses/LICENSE-2.0
#
#   Unless required by applicable law or agreed to in writing, software
#   distributed under the License is distributed on an "AS IS" BASIS,
#   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#   See the License for the specific language governing permissions and
#   limitations under the License.
#
#   See NOTICE file for details.
#
# *****************************************************************************
"""Shutting down while Java threads are running Python callbacks.

The callbacks are still running when shutdownJVM() returns.  When the
interpreter then finalizes, Python ends every thread that tries to take the GIL
again.  On Linux that is a forced unwind of the C++ stack, which must not run
the destructors of a call that has Java frames beneath it.  The process used to
crash with a segmentation fault at exit.
"""
import subprocess
import sys
import textwrap
import unittest

SCRIPT = textwrap.dedent("""
    import threading, time, jpype
    from jpype import JImplements, JOverride
    jpype.startJVM()
    Thread = jpype.JClass("java.lang.Thread")
    Executors = jpype.JClass("java.util.concurrent.Executors")
    started = threading.Event()

    @JImplements("java.lang.Runnable")
    class Inner:
        @JOverride
        def run(self):
            pass

    @JImplements("java.lang.Runnable")
    class Slow:
        @JOverride
        def run(self):
            started.set()
            for _ in range(40):
                time.sleep(0.02)
                try:
                    # A call back into Java, while shutdown is racing.
                    Executors.callable(Inner()).call()
                except BaseException:
                    pass

    for _ in range(6):
        thread = Thread(Slow())
        thread.setDaemon(True)
        thread.start()
    started.wait(10)
    time.sleep(0.05)
    jpype.shutdownJVM()
    print("shutdown returned", flush=True)
""")


class ShutdownWithCallbacksInFlightTest(unittest.TestCase):

    def testExitStatusIsClean(self):
        # The crash happens while the interpreter finalizes, after the script
        # has printed its last line, so only the exit status shows it.
        for attempt in range(3):
            result = subprocess.run([sys.executable, "-c", SCRIPT],
                                    capture_output=True, text=True, timeout=60)
            self.assertIn("shutdown returned", result.stdout, result.stderr)
            self.assertEqual(result.returncode, 0,
                             "attempt %d: %s" % (attempt, result.stderr[-500:]))


# A daemon thread that is converting an argument for a Java call, with a
# Java frame beneath it, when the JVM is shut down.  When the conversion
# returns the thread must not call into the dead JVM: that call never
# returns, and the thread holds the GIL while it waits.
CONVERSION_SCRIPT = textwrap.dedent("""
    import threading, jpype
    from jpype import JConversion
    jpype.startJVM()
    JS = jpype.JClass("java.lang.String")
    entered = threading.Event()
    release = threading.Event()
    finished = threading.Event()
    result = {}

    class Foo:
        pass

    @JConversion("java.lang.CharSequence", instanceof=Foo)
    def conv(jcls, obj):
        entered.set()
        release.wait()
        return "abc"

    def work():
        try:
            # Attaches this thread to the JVM as a daemon.
            result["daemon"] = jpype.JClass("java.lang.Thread").currentThread().isDaemon()
            JS("abcd").contains(Foo())
            result["exc"] = "none"
        except BaseException as ex:
            result["exc"] = type(ex).__name__
        finally:
            finished.set()

    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    assert entered.wait(20), "conversion never started"
    jpype.shutdownJVM()
    print("shutdown returned", flush=True)
    release.set()
    if not finished.wait(20):
        print("worker never finished", flush=True)
    print("main alive", result.get("daemon"), result.get("exc"), flush=True)
""")

# A Java daemon thread that is inside a Python proxy when the JVM is shut down.
PROXY_SCRIPT = textwrap.dedent("""
    import os, threading, time, jpype
    from jpype import JImplements, JOverride
    jpype.startJVM()
    Thread = jpype.JClass("java.lang.Thread")
    started = threading.Event()
    release = threading.Event()
    resumed = threading.Event()
    tid = []

    @JImplements("java.lang.Runnable")
    class Slow:
        @JOverride
        def run(self):
            tid.append(threading.get_native_id())
            started.set()
            release.wait()
            resumed.set()

    thread = Thread(Slow())
    thread.setDaemon(True)
    thread.start()
    assert started.wait(20), "proxy never started"
    jpype.shutdownJVM()
    print("shutdown returned", flush=True)
    release.set()
    assert resumed.wait(20), "proxy never resumed"
    # The abandoned thread ends itself; wait for the kernel to say so.
    path = "/proc/self/task/%d" % tid[0]
    for _ in range(300):
        if not os.path.exists(path):
            break
        time.sleep(0.1)
    print("thread gone", not os.path.exists(path), flush=True)
    print("main alive", flush=True)
""")

# The Python class customizer runs inside a Java call into JPype (newWrapper).
# The JVM is shut down while it waits, and then it raises: converting the
# error into a Java exception is a call into the dead JVM, from a thread that
# holds the GIL.
GATE_SCRIPT = textwrap.dedent("""
    import os, sys, threading, time, jpype
    from jpype import JImplementationFor
    jpype.startJVM()
    entered = threading.Event()
    release = threading.Event()
    raising = threading.Event()
    finished = threading.Event()
    tid = []

    @JImplementationFor("java.util.zip.Adler32")
    class _Custom:
        def __jclass_init__(cls):
            tid.append(threading.get_native_id())
            entered.set()
            release.wait()
            raising.set()
            raise RuntimeError("customizer failed")

    def work():
        try:
            jpype.JClass("java.util.zip.Adler32")
        except BaseException:
            pass
        finished.set()

    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    assert entered.wait(20), "customizer never started"
    jpype.shutdownJVM()
    print("shutdown returned", flush=True)
    release.set()
    assert raising.wait(20), "customizer never resumed"

    def state():
        try:
            with open("/proc/self/task/%d/stat" % tid[0]) as f:
                return f.read().rsplit(")", 1)[1].split()[0]
        except OSError:
            return "gone"

    # The thread has to be asleep (not on the CPU, not waiting for us) for a
    # sustained time, and must never come back from the Java call.
    calm = 0
    for _ in range(300):
        calm = calm + 1 if state() in ("S", "gone") else 0
        if calm >= 10:
            break
        time.sleep(0.1)
    print("parked", calm >= 10 and not finished.is_set(), flush=True)
    print("main alive", flush=True)
""")

# Same, but the interface is closed by hand with the JVM still running.
FORCED_GATE_SCRIPT = textwrap.dedent("""
    import os, sys, threading, time, jpype
    import _jpype
    from jpype import JImplementationFor
    jpype.startJVM()
    entered = threading.Event()
    release = threading.Event()

    @JImplementationFor("java.util.zip.Adler32")
    class _Custom:
        def __jclass_init__(cls):
            entered.set()
            release.wait()
            raise RuntimeError("customizer failed")

    def work():
        try:
            jpype.JClass("java.util.zip.Adler32")
        except BaseException:
            pass

    thread = threading.Thread(target=work, daemon=True)
    thread.start()
    assert entered.wait(20), "customizer never started"
    _jpype._closeJNIForTest()
    release.set()
    for _ in range(300):
        if _jpype._parkedCountForTest() == 1:
            break
        time.sleep(0.1)
    print("parked", _jpype._parkedCountForTest(), flush=True)
    print("main alive", flush=True)
    # The parked thread holds a monitor that the real shutdown needs.
    os._exit(0)
""")


# Threads that hold the GIL (inside C code) between calls into Java while the
# JVM shuts down.
GIL_HOLDER_SCRIPT = textwrap.dedent("""
    import ctypes, threading, time, jpype
    jpype.startJVM()
    sleep = ctypes.PyDLL(None).usleep      # a PyDLL call keeps the GIL
    StringBuilder = jpype.JClass("java.lang.StringBuilder")
    stop = threading.Event()
    seen = {}
    calls = []
    lock = threading.Lock()
    done = []

    def work():
        sb = StringBuilder()
        while not stop.is_set():
            time.sleep(0.0005)     # lets other threads run
            sleep(300)
            try:
                sb.append("x")
                n = 1
                with lock:
                    calls.append(n)
            except BaseException as ex:
                with lock:
                    seen[type(ex).__name__] = seen.get(type(ex).__name__, 0) + 1
        done.append(1)

    threads = [threading.Thread(target=work, daemon=True) for _ in range(12)]
    for t in threads:
        t.start()
    while len(calls) < 200:
        time.sleep(0.01)
    jpype.shutdownJVM()
    print("shutdown returned", flush=True)
    time.sleep(0.2)
    stop.set()
    for _ in range(300):
        if len(done) == len(threads):
            break
        time.sleep(0.1)
    print("workers done", len(done) == len(threads), flush=True)
    print("errors", sorted(seen), flush=True)
""")

# What a thread sees when it uses Java after shutdownJVM().
AFTER_SCRIPT = textwrap.dedent("""
    import jpype
    from jpype import JClass, JArray, JInt
    jpype.startJVM()
    sb = JClass("java.lang.StringBuilder")("x")
    text = JClass("java.lang.String")("hello")
    numbers = JArray(JInt)(3)
    point = JClass("java.awt.Point")(1, 2)
    jpype.shutdownJVM()

    def expect(name, call):
        try:
            call()
        except jpype.JVMNotRunning:
            print(name, "JVMNotRunning")
        except BaseException as ex:
            print(name, "WRONG", type(ex).__name__)
        else:
            print(name, "NO ERROR")

    def sync():
        with jpype.synchronized(sb):
            pass

    expect("method", lambda: sb.append("y"))
    expect("field", lambda: point.x)
    expect("array", lambda: numbers[0])
    expect("string", lambda: str(text))
    expect("new", lambda: JClass("java.lang.StringBuilder")())
    expect("synchronized", sync)
    # Dropping the last reference to a Java object is silent.
    del sb, text, numbers, point
    print("dropped")
""")


def run_script(script, timeout=45):
    try:
        return subprocess.run([sys.executable, "-c", script], capture_output=True,
                              text=True, timeout=timeout)
    except subprocess.TimeoutExpired as ex:
        out = ex.stdout.decode() if isinstance(ex.stdout, bytes) else (ex.stdout or "")
        err = ex.stderr.decode() if isinstance(ex.stderr, bytes) else (ex.stderr or "")
        raise AssertionError("script hung after %ds\nstdout: %s\nstderr: %s"
                             % (timeout, out, err[-500:]))


linux_only = unittest.skipUnless(sys.platform.startswith("linux"),
                                 "reads /proc/self/task")


class ShutdownWithThreadsInJavaCallsTest(unittest.TestCase):

    def testConversionResumedAfterShutdown(self):
        """A thread that resumes in a conversion callback after shutdown.

        Without the fix the thread calls into the dead JVM while holding the
        GIL, and the process hangs.  This is the detection test for that hang.
        """
        result = run_script(CONVERSION_SCRIPT)
        self.assertEqual(result.returncode, 0, result.stderr[-500:])
        self.assertIn("shutdown returned", result.stdout)
        self.assertNotIn("worker never finished", result.stdout)
        # The conversion fails (a str is not a Java object) and cleaning up
        # after it must not call into the JVM.  The worker gets an exception.
        self.assertRegex(result.stdout, r"main alive True (JVMNotRunning|TypeError)")

    @linux_only
    def testErrorConversionAfterShutdownParksThread(self):
        """A class customizer that raises after the JVM was shut down.

        The error has to be turned into a Java exception, which is a call
        into the dead JVM from a thread holding the GIL.  The thread must be
        stopped without that call and without keeping the GIL.
        """
        result = run_script(GATE_SCRIPT)
        self.assertEqual(result.returncode, 0, result.stderr[-500:])
        self.assertIn("shutdown returned", result.stdout)
        self.assertIn("parked True", result.stdout)
        self.assertIn("main alive", result.stdout)
        self.assertNotIn("unexpected error occurred", result.stderr)

    @linux_only
    def testProxyResumedAfterShutdown(self):
        """Regression test: a proxy call resumed after shutdown ends its thread.

        The thread is stopped by the proxy code that predates the JNI guards,
        and this test passes without them.  It does not show the guards in
        hostInvoke; it only checks that a proxy thread resumed after shutdown
        is gone and that the interpreter exits normally.
        """
        result = run_script(PROXY_SCRIPT)
        self.assertEqual(result.returncode, 0, result.stderr[-500:])
        self.assertIn("main alive", result.stdout)
        self.assertIn("thread gone True", result.stdout)
        self.assertIn("blocked python proxy", result.stderr)

    def testShutdownWithThreadsHoldingGil(self):
        """Regression test: threads that hold the GIL and call Java during shutdown.

        Twelve threads alternate between a C call that keeps the GIL and a
        Java call, and the JVM is shut down under them.  Each call either
        completes or raises JVMNotRunning, and shutdown returns.

        This does not detect the hang: it passes on the code without the JNI
        guards, because the window in which a GIL holder can reach a dying
        JVM is a few milliseconds and cannot be forced from Python.  It
        checks that the guards do not break the threads that merely race
        with shutdown.
        """
        result = run_script(GIL_HOLDER_SCRIPT)
        self.assertEqual(result.returncode, 0, result.stderr[-500:])
        self.assertIn("shutdown returned", result.stdout)
        self.assertIn("workers done True", result.stdout)
        self.assertIn("errors ['JVMNotRunning']", result.stdout)

    def testJavaUseAfterShutdown(self):
        """Regression test: every kind of Java use after shutdown raises.

        The entry points already check that the JVM is running, so this
        passes without the JNI guards.  It does not detect the hang.  It
        pins the exception a caller sees, and that dropping the last
        reference to a Java object afterwards is silent.
        """
        result = run_script(AFTER_SCRIPT)
        self.assertEqual(result.returncode, 0, result.stderr[-500:])
        for name in ("method", "field", "array", "string", "new", "synchronized"):
            self.assertIn("%s JVMNotRunning" % name, result.stdout, result.stderr[-500:])
        self.assertIn("dropped", result.stdout)

    @unittest.skipUnless(hasattr(__import__("_jpype"), "_closeJNIForTest"),
                         "needs the instrumented build")
    def testErrorConversionAfterBarrierParksThread(self):
        """The same as the real-shutdown test, closing the interface by hand.

        Runs only on a build with the test hooks.  The JVM stays alive, so
        the parked thread can be counted.
        """
        result = run_script(FORCED_GATE_SCRIPT)
        self.assertEqual(result.returncode, 0, result.stderr[-500:])
        self.assertIn("parked 1", result.stdout)
        self.assertIn("main alive", result.stdout)
        self.assertNotIn("unexpected error occurred", result.stderr)


if __name__ == "__main__":
    unittest.main()
