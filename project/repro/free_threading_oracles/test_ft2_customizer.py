# *****************************************************************************
#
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
"""Class customizers registered or run while another thread builds the class.

JClassHints.registerClassImplementation() appends the prototype and then
applies it retroactively only if ``instantiated`` is already set.  The class
factory reads the prototypes in _jclassPre and sets ``instantiated`` much
later, in _jclassPost.  A registration that lands in between is neither part
of the class nor applied retroactively: it is silently lost.

The class factory also makes every other thread wait for a class whose post
load step (customizers) is still running.  A customizer that hands work to
another thread and waits for it deadlocks if that work needs the class.

Each scenario runs in its own interpreter: they register customizers, which
is process wide state.
"""
import os
import subprocess
import sys
import unittest


def _run(script, *args, timeout=90):
    env = dict(os.environ)
    env.pop("CLASSPATH", None)
    result = subprocess.run([sys.executable, "-c", script] + [str(a) for a in args],
                            capture_output=True, text=True, timeout=timeout, env=env)
    return result, (result.stdout + result.stderr)[-3000:]


# The class build is held at a known point (the __set_name__ of a member that
# an earlier customizer copied into the class, called by type creation, i.e.
# after _jclassPre and before _jclassPost) while another thread registers a
# second customizer.  This makes the race window deterministic.
_DURING_BUILD = r'''
import threading, jpype
from jpype import JImplementationFor, JClass
jpype.startJVM()
name = "java.util.concurrent.Exchanger"
registered = []

class Hook:
    def __call__(self, *args):
        pass
    def __set_name__(self, owner, attr):
        if not owner.__name__.startswith("java."):
            return  # the prototype class itself
        def register():
            @JImplementationFor(name)
            class Late:
                def ft2_late(self):
                    return "late"
            registered.append(True)
        t = threading.Thread(target=register)
        t.start()
        t.join(10)

@JImplementationFor(name)
class Early:
    ft2_hook = Hook()

cls = JClass(name)
assert registered == [True], registered
print("APPLIED" if hasattr(cls, "ft2_late") else "LOST", flush=True)
'''


# No hook: one thread builds a not yet loaded class while another registers a
# customizer for it after a random delay.  Every trial uses a fresh class.
_NATURAL = r'''
import random, sys, threading, time, jpype
from jpype import JImplementationFor, JClass
jpype.startJVM()
FileSystems = JClass("java.nio.file.FileSystems")
URI = JClass("java.net.URI")
Files = JClass("java.nio.file.Files")
Class = JClass("java.lang.Class")
loader = JClass("java.lang.ClassLoader").getSystemClassLoader()
jrt = FileSystems.getFileSystem(URI.create("jrt:/"))
names = []
for module in ["java.base", "java.desktop", "java.sql", "java.xml",
               "java.management", "java.naming", "java.logging"]:
    it = Files.walk(jrt.getPath("/modules/" + module)).iterator()
    while it.hasNext():
        p = str(it.next())
        if (p.endswith(".class") and "$" not in p and "module-info" not in p
                and "package-info" not in p):
            n = p.split("/", 3)[3][:-6].replace("/", ".")
            if n.startswith(("java.", "javax.")) and ".internal." not in n:
                names.append(n)
random.seed(int(sys.argv[1]))
random.shuffle(names)
lost = tried = 0
deadline = time.monotonic() + 6
for name in names:
    if tried >= 400 or time.monotonic() > deadline:
        break
    if name in jpype._jcustomizer._jpype._hints:
        continue
    try:
        if not (Class.forName(name, False, loader).getModifiers() & 1):
            continue
    except Exception:
        continue
    barrier = threading.Barrier(2)
    failed = []
    def register(delay=random.uniform(0, 0.003)):
        barrier.wait()
        end = time.perf_counter() + delay
        while time.perf_counter() < end:
            pass
        @JImplementationFor(name)
        class Proto:
            def ft2_late(self):
                return 1
    def build():
        barrier.wait()
        try:
            JClass(name)
        except Exception as ex:
            failed.append(ex)
    threads = [threading.Thread(target=register), threading.Thread(target=build)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(10)
    if failed:
        continue
    tried += 1
    if not hasattr(JClass(name), "ft2_late"):
        lost += 1
print("RESULT tried=%d lost=%d" % (tried, lost), flush=True)
'''


# A customizer that waits for a worker thread which needs the same class.
_HANDOFF = r'''
import threading, jpype
from jpype import JImplementationFor, JClass
jpype.startJVM()
name = "java.util.concurrent.Phaser"
result = {}

@JImplementationFor(name)
class Customizer:
    def __jclass_init__(cls):
        def worker():
            result["cls"] = JClass(name)
        t = threading.Thread(target=worker, daemon=True)
        t.start()
        t.join(5)
        result["blocked"] = t.is_alive()

JClass(name)
print("BLOCKED" if result.get("blocked") else "OK", flush=True)
'''


class CustomizerRegistrationRaceTest(unittest.TestCase):

    def testRegistrationWhileClassIsBuiltIsApplied(self):
        # Deterministic: the second customizer is registered (by another
        # thread) after _jclassPre read the list and before _jclassPost set
        # "instantiated".
        result, output = _run(_DURING_BUILD)
        self.assertEqual(result.returncode, 0, output)
        self.assertIn("APPLIED", result.stdout,
                      "customizer registered during the class build was lost:\n" + output)

    def testConcurrentRegistrationIsNeverLost(self):
        # Probabilistic (about 0.3 to 1% of the trials lose the customizer on
        # a free-threaded build).
        result, output = _run(_NATURAL, 1)
        self.assertEqual(result.returncode, 0, output)
        self.assertIn("RESULT", result.stdout, output)
        self.assertIn(" lost=0", result.stdout,
                      "customizers registered concurrently with the class build were lost:\n"
                      + output)


class CustomizerThreadHandoffTest(unittest.TestCase):

    def testCustomizerMayWaitForThreadUsingItsClass(self):
        # The worker's JClass(name) waits on the type factory monitor, which
        # the customizing thread holds until the customizer returns.
        result, output = _run(_HANDOFF)
        self.assertEqual(result.returncode, 0, output)
        self.assertIn("OK", result.stdout,
                      "a worker thread needing the class blocked until the customizer "
                      "(which waits for it) gave up:\n" + output)


if __name__ == "__main__":
    unittest.main()
