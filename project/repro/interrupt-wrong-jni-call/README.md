# After Ctrl-C the next Java call aborts the JVM under -Xcheck:jni

Wrong: with `interrupt=False` (the default of an interactive session), one Ctrl-C and then any
Java method call or field read ends the process with `FATAL ERROR in native method: Wrong
object class or methodID passed to JNI call`.

Run: `python repro.py` with `JAVA_HOME` set (Linux or macOS).
Expected: the call returns.
Cause: `JPJavaFrame::clearInterrupt` calls the static method `JPypeContext.clearInterrupt`
with `CallVoidMethodA`, the function for instance methods.  HotSpot lets it pass unless the
JNI checks are on.
Control: the same without `-Xcheck:jni`, and with it but without the signal.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64.
