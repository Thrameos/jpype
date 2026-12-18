import os, random, signal, sys, threading
import jpype

trials = int(sys.argv[1])
# A process started in the background of a shell can inherit SIGINT as ignored,
# in which case Python does not install its own handler.
signal.signal(signal.SIGINT, signal.default_int_handler)
jpype.startJVM(interrupt=False)
Thread = jpype.JClass("java.lang.Thread")
Object = jpype.JClass("java.lang.Object")
done = 0
result = "OK"
try:
    for i in range(trials):
        timer = threading.Timer(random.uniform(0.001, 0.005), os.kill,
                                (os.getpid(), signal.SIGINT))
        timer.start()
        try:
            if i % 2 == 0:
                Thread.sleep(30000)
                result = "trial %d: Thread.sleep returned" % i
                break
            lock = Object()
            with jpype.synchronized(lock):
                # Object.wait is allowed to return without a notify (a
                # spurious wakeup), so wait again until the interrupt arrives.
                while True:
                    lock.wait()
        except KeyboardInterrupt:
            timer.join()
            done += 1
        except BaseException as ex:
            result = "trial %d: %s: %s" % (i, type(ex).__name__, ex)
            break
except KeyboardInterrupt:
    # The interrupt was not delivered by the blocking call that was waiting
    # for it and showed up later.
    result = "trial %d: KeyboardInterrupt arrived late" % done
    import traceback; print("TRIAL tb: " + " || ".join(l.strip() for l in traceback.format_exc().splitlines() if l.strip().startswith(("File","timer","self","Thread","lock","with","for","signaled","gotit","while"))), flush=True)
print("RESULT %d %s" % (done, result), flush=True)
os._exit(0 if result == "OK" else 1)
