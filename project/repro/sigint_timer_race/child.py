"""Instrumented variant of _RACE_SCRIPT.
argv: trials variant(old|new) dmin dmax
Records, per trial, the phase in which each KeyboardInterrupt surfaced:
  pre    = after Timer() creation, in/after timer.start(), before the blocking call line
  block  = inside the blocking Java call region (same extent as the test's inner try minus timer.start)
  post   = after the first KI was caught: timer.join() plus a 15 ms window of Python + short Java calls
Also emulates the test's verdict for the chosen variant (old: timer.start() outside the inner try).
"""
import os, random, signal, sys, threading, time, collections
import jpype
trials = int(sys.argv[1]); variant = sys.argv[2]; dmin = float(sys.argv[3]); dmax = float(sys.argv[4])
signal.signal(signal.SIGINT, signal.default_int_handler)
jpype.startJVM(interrupt=False)
Thread = jpype.JClass("java.lang.Thread")
Object = jpype.JClass("java.lang.Object")
Math = jpype.JClass("java.lang.Math")
tally = collections.Counter()
kills = [0]
def fire():
    kills[0] += 1
    os.kill(os.getpid(), signal.SIGINT)
verdict = "OK"
maxgap = 0.0
gaps_over = 0
for i in range(trials):
    kis = []
    other = None
    phase = "pre"
    t0 = t1 = None
    while True:   # re-entered if a KI lands in the post window
        try:
            if phase == "pre":
                delay = random.uniform(dmin, dmax)
                timer = threading.Timer(delay, fire)
                t0 = time.monotonic()
                timer.start()
                t1 = time.monotonic()
                phase = "block"
                if i % 2 == 0:
                    Thread.sleep(30000)
                    other = "Thread.sleep returned"
                else:
                    lock = Object()
                    with jpype.synchronized(lock):
                        while True:
                            lock.wait()
            # post window
            phase = "post"
            timer.join()
            if len(sys.argv) > 5 and sys.argv[5] == "sleep":
                time.sleep(0.015)
                Math.abs(1)
            else:
                end = time.monotonic() + 0.015
                while time.monotonic() < end:
                    Math.abs(1)
            Thread.sleep(2)   # a blocking call that would trip over a stale Java interrupt
            break
        except KeyboardInterrupt:
            kis.append(phase)
            phase = "post"
        except BaseException as ex:
            other = "%s: %s" % (type(ex).__name__, ex)
            phase = "post"
            nother = locals().get('nother', 0) + 1
            if nother > 20: break
    if t1 is not None:
        gap = t1 - t0
        maxgap = max(maxgap, gap)
        if gap >= delay: gaps_over += 1
    key = ",".join(kis) + ("|" + other if other else "")
    tally[key] += 1
    if key != "block":
        print("TRIAL %d delay=%.4f startgap=%.4f kis=%s other=%s" % (i, delay, (t1 - t0) if t1 else -1, kis, other), flush=True)
        # what the real test would have said
        if verdict == "OK":
            if kis == ["pre"]:
                verdict = "OK" if variant == "new" else "trial %d: KeyboardInterrupt arrived late" % i
            else:
                verdict = "trial %d: anomaly %s" % (i, key)
print("TALLY %s kills=%d maxstartgap=%.4f startgap>=delay:%d" % (dict(tally), kills[0], maxgap, gaps_over), flush=True)
print("RESULT %s" % verdict, flush=True)
os._exit(0 if verdict == "OK" else 1)
