import threading, time, jpype, faulthandler
faulthandler.dump_traceback_later(20, exit=True)
from jpype import JImplements, JOverride, JConversion
jpype.startJVM()
Thread = jpype.JClass("java.lang.Thread")
JS = jpype.JClass("java.lang.String")
started = threading.Event()

class Foo:
    pass

@JConversion("java.lang.CharSequence", instanceof=Foo)
def conv(jcls, obj):
    for i in range(100):
        time.sleep(0.002)
    return "abc"

@JImplements("java.lang.Runnable")
class Slow:
    @JOverride
    def run(self):
        started.set()
        while True:
            try:
                JS("abcd").contains(Foo())
            except BaseException:
                pass

for _ in range(6):
    t = Thread(Slow()); t.setDaemon(True); t.start()
started.wait(10)
time.sleep(0.2)
print("calling shutdown", flush=True)
jpype.shutdownJVM()
print("shutdown returned", flush=True)
