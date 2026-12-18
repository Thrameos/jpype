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
"""A customizer registered while its class is being created must not be lost.

JClassHints.registerClassImplementation() appends the prototype and applies it
retroactively only if ``instantiated`` is already set.  The class factory reads
the prototypes in _jclassPre, but ``instantiated`` is only set later, in
_jclassPost (applyInitializer).  A registration from another thread that falls
between the two is neither copied into the new class nor applied retroactively.

Each scenario runs in its own interpreter (fresh JVM, fresh classes), so the
tests are safe under the parallel runner.
"""
import os
from pathlib import Path
import subprocess
import sys
import unittest

import common

CLASSES = Path(__file__).resolve().parents[1] / "classes"


def _run(script, marker, timeout=90):
    env = dict(os.environ)
    env.pop("CLASSPATH", None)
    result = subprocess.run(
        [sys.executable, "-c", script, str(CLASSES)],
        capture_output=True, text=True, timeout=timeout, env=env,
    )
    output = result.stdout + result.stderr
    if result.returncode != 0 or marker not in result.stdout:
        raise AssertionError("scenario failed (rc=%d):\n%s"
                             % (result.returncode, output))


class CustomizerDuringCreationTest(unittest.TestCase):

    def testRegistrationDuringClassCreationIsApplied(self):
        # Deterministic: hold the creating thread between _jclassPre and
        # _jclassPost (the same hook the class hints tests use) and register
        # the customizer from a second thread in that window.
        script = r'''
import sys
import threading
import _jpype
import jpype

name = "java.util.concurrent.Exchanger"
published = threading.Event()
release = threading.Event()
original_post = _jpype._jclassPost

def delayed_post(cls, *args):
    if cls.__name__ == name:
        published.set()
        if not release.wait(10):
            raise RuntimeError("class creation was not released")
    return original_post(cls, *args)

_jpype._jclassPost = delayed_post
jpype.startJVM(classpath=[sys.argv[1]])

result = {}
def create():
    result["cls"] = jpype.JClass(name)

creator = threading.Thread(target=create, daemon=True)
creator.start()
assert published.wait(10), "class was not created"

def register():
    @jpype.JImplementationFor(name)
    class Late:
        def ftMarker(self):
            return "customized"

registrar = threading.Thread(target=register, daemon=True)
registrar.start()
registrar.join(10)
assert not registrar.is_alive(), "registration deadlocked"
release.set()
creator.join(10)
assert not creator.is_alive(), "class creation deadlocked"
cls = jpype.JClass(name)
assert hasattr(cls, "ftMarker"), "customizer registered during creation was lost"
print("CUSTOMIZER APPLIED", flush=True)
'''
        _run(script, "CUSTOMIZER APPLIED")

    def testRegistrationRacingFirstUseIsApplied(self):
        # Uninstrumented: race the registration against the first use of
        # many distinct, not yet loaded JDK classes.
        script = r'''
import sys
import threading
import jpype

jpype.startJVM(classpath=[sys.argv[1]])
names = [
    "java.util.concurrent.%s" % n for n in (
        "Exchanger", "Phaser", "CyclicBarrier", "CountDownLatch", "Semaphore",
        "ConcurrentSkipListMap", "ConcurrentSkipListSet", "ConcurrentLinkedDeque",
        "LinkedTransferQueue", "PriorityBlockingQueue", "DelayQueue",
        "SynchronousQueue", "ArrayBlockingQueue", "LinkedBlockingDeque",
        "CopyOnWriteArraySet", "ForkJoinPool", "RecursiveTask", "RecursiveAction",
        "CompletableFuture", "FutureTask", "ThreadLocalRandom",
        "ScheduledThreadPoolExecutor", "ExecutorCompletionService",
        "CountedCompleter", "SubmissionPublisher", "Executors",
        "ConcurrentLinkedQueue", "LinkedBlockingQueue", "ThreadPoolExecutor",
        "CopyOnWriteArrayList", "TimeUnit", "ConcurrentHashMap")
] + [
    "java.util.concurrent.atomic.%s" % n for n in (
        "AtomicBoolean", "AtomicInteger", "AtomicLong", "AtomicReference",
        "AtomicIntegerArray", "AtomicLongArray", "AtomicReferenceArray",
        "LongAdder", "DoubleAdder", "LongAccumulator", "DoubleAccumulator",
        "AtomicMarkableReference", "AtomicStampedReference")
] + [
    "java.util.concurrent.locks.%s" % n for n in (
        "ReentrantLock", "ReentrantReadWriteLock", "StampedLock", "LockSupport")
]
lost = []
for name in names:
    barrier = threading.Barrier(2)
    def create():
        barrier.wait()
        jpype.JClass(name)
    def register():
        barrier.wait()
        # A burst of registrations spans the class creation, so some of
        # them land between _jclassPre and _jclassPost.
        for k in range(300):
            proto = type("Late%d" % k, (), {"ftMarker%d" % k: lambda self: k})
            jpype.JImplementationFor(name)(proto)
    threads = [threading.Thread(target=create), threading.Thread(target=register)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    cls = jpype.JClass(name)
    missing = [k for k in range(300) if not hasattr(cls, "ftMarker%d" % k)]
    if missing:
        lost.append((name, missing))
assert not lost, "customizers lost for %d of %d classes: %s" % (len(lost), len(names), lost[:5])
print("CUSTOMIZER APPLIED", flush=True)
'''
        _run(script, "CUSTOMIZER APPLIED")

    def testBaseRegisteredDuringClassCreationIsRejected(self):
        # A base class has to be in place before the class is built, so one
        # registered while the class is being created must raise instead of
        # being dropped without notice.
        script = r'''
import sys
import threading
import _jpype
import jpype

name = "java.util.concurrent.Exchanger"
published = threading.Event()
release = threading.Event()
original_post = _jpype._jclassPost

def delayed_post(cls, *args):
    if cls.__name__ == name:
        published.set()
        if not release.wait(10):
            raise RuntimeError("class creation was not released")
    return original_post(cls, *args)

_jpype._jclassPost = delayed_post
jpype.startJVM(classpath=[sys.argv[1]])

creator = threading.Thread(target=lambda: jpype.JClass(name), daemon=True)
creator.start()
assert published.wait(10), "class was not created"

outcome = []
def register():
    try:
        class Mixin:
            pass
        jpype.JImplementationFor(name, base=True)(Mixin)
        outcome.append("accepted")
    except TypeError as ex:
        outcome.append("TypeError")

registrar = threading.Thread(target=register, daemon=True)
registrar.start()
registrar.join(10)
release.set()
creator.join(10)
assert outcome == ["TypeError"], "base registered during creation: %r" % outcome
print("BASE REJECTED", flush=True)
'''
        _run(script, "BASE REJECTED")
