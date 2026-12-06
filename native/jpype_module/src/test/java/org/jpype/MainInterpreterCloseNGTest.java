/* ****************************************************************************
  Licensed under the Apache License, Version 2.0 (the "License");
  you may not use this file except in compliance with the License.
  You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

  Unless required by applicable law or agreed to in writing, software
  distributed under the License is distributed on an "AS IS" BASIS,
  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
  See the License for the specific language governing permissions and
  limitations under the License.

  See NOTICE file for details.
**************************************************************************** */
package org.jpype;

import java.io.BufferedReader;
import java.io.File;
import java.io.InputStreamReader;
import java.lang.reflect.Constructor;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.TimeUnit;
import org.testng.SkipException;
import org.testng.annotations.Test;

import static org.testng.Assert.assertEquals;
import static org.testng.Assert.assertFalse;
import static org.testng.Assert.assertTrue;

public class MainInterpreterCloseNGTest
{

  private static MainInterpreter newInterpreter() throws Exception
  {
    Constructor<MainInterpreter> ctor = MainInterpreter.class.getDeclaredConstructor();
    ctor.setAccessible(true);
    return ctor.newInstance();
  }

  @Test
  public void testCloseWithoutStartIsNoOp() throws Exception
  {
    // An interpreter this object did not start, including one owned by a
    // Python process hosting the JVM, must not be finalized by close().
    MainInterpreter interpreter = newInterpreter();
    interpreter.close();
    interpreter.close();
    assertFalse(interpreter.isJava());
  }

  // The child closes the main interpreter with a subinterpreter open and
  // another thread running Python, then calls into Python after close.
  private static final String CHILD = String.join("\n",
          "import java.util.concurrent.atomic.AtomicReference;",
          "import org.jpype.*;",
          "public class Child {",
          "  public static void main(String[] args) throws Exception {",
          "    MainInterpreter main = MainInterpreter.getInstance();",
          "    main.start();",
          "    Script script = new Script(main);",
          "    script.exec(\"import jpype\\n\"",
          "        + \"try:\\n\"",
          "        + \"    jpype.JClass('org.jpype.MainInterpreter').getInstance().close()\\n\"",
          "        + \"    err = ''\\n\"",
          "        + \"except Exception as e:\\n\"",
          "        + \"    err = str(e)\\n\");",
          "    System.out.println(\"inside: \" + script.eval(\"err\"));",
          "    SubInterpreter sub = new SubInterpreter();",
          "    try { sub.start(); }",
          "    catch (RuntimeException ex) {",
          "      if (String.valueOf(ex.getMessage()).contains(\"Subinterpreters not supported\")) { System.out.println(\"skip\"); System.exit(0); }",
          "      throw ex;",
          "    }",
          "    Script subScript = new Script(sub);",
          "    System.out.println(\"sub: \" + subScript.eval(\"2 + 2\"));",
          "    script.exec(\"import threading, time\\nstarted = threading.Event()\");",
          "    AtomicReference<Object> outcome = new AtomicReference<>();",
          "    Thread busy = new Thread(() -> {",
          "      try { script.exec(\"started.set()\\ntime.sleep(1)\"); outcome.set(\"finished\"); }",
          "      catch (Throwable ex) { outcome.set(ex); }",
          "    });",
          "    busy.start();",
          "    System.out.println(\"started: \" + script.eval(\"started.wait(10)\"));",
          "    main.close();",
          "    busy.join(10000);",
          "    System.out.println(\"busy: \" + outcome.get());",
          "    for (Script s : new Script[]{script, subScript}) {",
          "      try { s.eval(\"1\"); System.out.println(\"after: not refused\"); }",
          "      catch (IllegalStateException ex) { System.out.println(\"after: \" + ex.getMessage()); }",
          "    }",
          "  }",
          "}",
          "");

  // Closing a started main interpreter ends Python for the whole JVM, so
  // these run in a child JVM rather than in the shared test JVM.
  @Test(timeOut = 120000)
  public void testCloseWithSubinterpreterAndBusyThread() throws Exception
  {
    String out = runChild(CHILD);
    if (out.contains("skip"))
      throw new org.testng.SkipException("Subinterpreters not supported");
    assertTrue(out.contains("cannot be closed from a call running in it"), out);
    assertTrue(out.contains("sub: 4"), out);
    assertTrue(out.contains("busy: finished"), out);
    assertEquals(out.split("after: Python interpreter is closed", -1).length - 1, 2, out);
    // threading is imported after the subinterpreter starts; finalizing
    // must still find the starting thread's own thread state.
    assertFalse(out.contains("Exception ignored"), out);
  }

  // The child closes from a thread other than the one that started Python,
  // which is still alive; Python threads and atexit handlers still finish.
  private static final String CHILD_OTHER_THREAD = String.join("\n",
          "import org.jpype.*;",
          "public class Child {",
          "  public static void main(String[] args) throws Exception {",
          "    MainInterpreter main = MainInterpreter.getInstance();",
          "    main.start();",
          "    new Script(main).exec(\"import atexit, threading, time\\n\"",
          "        + \"def work():\\n\"",
          "        + \"    time.sleep(0.5)\\n\"",
          "        + \"    print('worker: finished', flush=True)\\n\"",
          "        + \"threading.Thread(target=work).start()\\n\"",
          "        + \"atexit.register(lambda: print('atexit: ran', flush=True))\\n\");",
          "    Thread closer = new Thread(main::close);",
          "    closer.start();",
          "    closer.join(30000);",
          "    System.out.println(closer.isAlive() ? \"close: hung\" : \"close: returned\");",
          "    System.exit(0);",
          "  }",
          "}",
          "");

  @Test(timeOut = 120000)
  public void testCloseFromAnotherThread() throws Exception
  {
    String out = runChild(CHILD_OTHER_THREAD);
    assertTrue(out.contains("close: returned"), out);
    assertTrue(out.contains("worker: finished"), out);
    assertTrue(out.contains("atexit: ran"), out);
  }

  private static final String CHILD_INTERACTIVE = String.join("\n",
          "import org.jpype.*;",
          "public class Child {",
          "  public static void main(String[] args) throws Exception {",
          "    MainInterpreter main = MainInterpreter.getInstance();",
          "    main.start();",
          "    Thread repl = new Thread(main::interactive);",
          "    repl.start();",
          "    Thread.sleep(1000);",
          "    Thread closer = new Thread(main::close);",
          "    closer.start();",
          "    closer.join(1500);",
          "    System.out.println(closer.isAlive() ? \"close: waiting\" : \"close: returned early\");",
          "    closer.join(30000);",
          "    repl.join(30000);",
          "    System.out.println(closer.isAlive() ? \"close: hung\" : \"close: returned\");",
          "    System.exit(0);",
          "  }",
          "}",
          "");

  @Test(timeOut = 120000)
  public void testCloseWaitsForInteractiveSession() throws Exception
  {
    // close() from another thread waits for a running interactive session,
    // which ends when its input does.
    Process p = startChild(CHILD_INTERACTIVE);
    try
    {
      java.io.InputStream in = p.getInputStream();
      StringBuilder out = new StringBuilder();
      while (out.indexOf("close: ") < 0 || out.indexOf("\n", out.indexOf("close: ")) < 0)
      {
        int c = in.read();
        if (c < 0)
          break;
        out.append((char) c);
      }
      p.getOutputStream().close();
      out.append(new String(in.readAllBytes(), StandardCharsets.UTF_8));
      assertTrue(p.waitFor(60, TimeUnit.SECONDS), out.toString());
      String text = out.toString();
      assertTrue(text.contains("close: waiting"), text);
      assertTrue(text.contains("close: returned"), text);
      assertEquals(p.exitValue(), 0, text);
    } finally
    {
      p.destroyForcibly();
    }
  }

  private static final String CHILD_SUB_OTHER_THREAD = String.join("\n",
          "import org.jpype.*;",
          "import java.util.concurrent.*;",
          "import java.util.concurrent.atomic.AtomicReference;",
          "public class Child {",
          "  public static void main(String[] args) throws Exception {",
          "    MainInterpreter.getInstance().start();",
          "    AtomicReference<Object> made = new AtomicReference<>();",
          "    CountDownLatch started = new CountDownLatch(1), closed = new CountDownLatch(1);",
          "    Thread starter = new Thread(() -> {",
          "      try {",
          "        SubInterpreter sub = new SubInterpreter();",
          "        sub.start();",
          "        new Script(sub).exec(\"import threading\");",
          "        made.set(sub);",
          "      } catch (Throwable ex) { made.set(ex); }",
          "      started.countDown();",
          "      try { closed.await(); } catch (InterruptedException ex) { }",
          "    });",
          "    starter.start();",
          "    started.await();",
          "    if (made.get() instanceof Throwable) {",
          "      Throwable ex = (Throwable) made.get();",
          "      if (String.valueOf(ex.getMessage()).contains(\"Subinterpreters not supported\")) { System.out.println(\"skip\"); System.exit(0); }",
          "      throw new RuntimeException(ex);",
          "    }",
          "    Thread closer = new Thread(((SubInterpreter) made.get())::close);",
          "    closer.start();",
          "    closer.join(30000);",
          "    System.out.println(closer.isAlive() ? \"close: hung\" : \"close: returned\");",
          "    System.out.flush();",
          "    Runtime.getRuntime().halt(0);",
          "  }",
          "}",
          "");

  @Test(timeOut = 120000)
  public void testCloseSubinterpreterFromAnotherThread() throws Exception
  {
    // A subinterpreter that imported threading is closed from a thread
    // other than the one that started it, which is still alive.
    String out = runChild(CHILD_SUB_OTHER_THREAD);
    if (out.contains("skip"))
      throw new org.testng.SkipException("Subinterpreters not supported");
    assertTrue(out.contains("close: returned"), out);
  }

  // Starts a subinterpreter with a configuration CPython rejects, then
  // checks that this thread still has its own thread state in main: the
  // threading.local value set before is still there.
  private static final String CHILD_REJECTED_CONFIG = String.join("\n",
          "import org.jpype.*;",
          "import python.lang.*;",
          "import java.lang.reflect.*;",
          "public class Child {",
          "  public static void main(String[] args) throws Exception {",
          "    MainInterpreter main = MainInterpreter.getInstance();",
          "    main.start();",
          "    PyBuiltIn b = main.getBuiltIn();",
          "    PyDict scope = b.getBackend().newDict();",
          "    b.exec(\"import threading\\nL = threading.local()\\nL.x = 1\\n\", scope, scope);",
          "    Method m = SubInterpreter.class.getDeclaredMethod(\"start\", boolean.class, boolean.class,",
          "        boolean.class, boolean.class, boolean.class, boolean.class, boolean.class);",
          "    m.setAccessible(true);",
          "    try {",
          "      m.invoke(new SubInterpreter(), false, false, false, true, false, false, true);",
          "      System.out.println(\"started\");",
          "    } catch (InvocationTargetException ex) {",
          "      if (String.valueOf(ex.getCause().getMessage()).contains(\"Subinterpreters not supported\")) { System.out.println(\"skip\"); System.exit(0); }",
          "    }",
          "    System.out.println(\"local kept: \" + b.eval(\"hasattr(L, 'x')\", scope, scope));",
          "    main.close();",
          "  }",
          "}",
          "");

  @Test(timeOut = 120000)
  public void testRejectedSubinterpreterConfigKeepsThreadState() throws Exception
  {
    String out = runChild(CHILD_REJECTED_CONFIG, "--add-opens=org.jpype/org.jpype=ALL-UNNAMED");
    if (out.contains("skip"))
      throw new org.testng.SkipException("Subinterpreters not supported");
    assertFalse(out.contains("started"), out);
    assertTrue(out.contains("local kept: True"), out);
  }

  // A subinterpreter whose startup fails after its JPype context exists:
  // a WrapperService provider, found through this thread's context class
  // loader, throws.
  private static final String CHILD_FAILED_START = String.join("\n",
          "import org.jpype.*;",
          "import java.net.*;",
          "import java.nio.file.*;",
          "public class Child {",
          "  public static class Boom implements WrapperService {",
          "    public String[] getModuleNames() { return new String[0]; }",
          "    public String getVersion() { return \"0\"; }",
          "    public Iterable<String> getResources() { throw new IllegalStateException(\"boom\"); }",
          "  }",
          "  public static void main(String[] args) throws Exception {",
          "    MainInterpreter.getInstance().start();",
          "    Path dir = Files.createTempDirectory(\"jpype-spi\");",
          "    Path services = dir.resolve(\"META-INF/services\");",
          "    Files.createDirectories(services);",
          "    Files.write(services.resolve(\"org.jpype.WrapperService\"), \"Child$Boom\\n\".getBytes());",
          "    ClassLoader own = Thread.currentThread().getContextClassLoader();",
          "    SubInterpreter sub = new SubInterpreter();",
          "    Thread.currentThread().setContextClassLoader(new URLClassLoader(new URL[]{dir.toUri().toURL()}, Child.class.getClassLoader()));",
          "    try {",
          "      sub.start();",
          "      System.out.println(\"started\");",
          "    } catch (RuntimeException ex) {",
          "      if (String.valueOf(ex.getMessage()).contains(\"Subinterpreters not supported\")) { System.out.println(\"skip\"); System.exit(0); }",
          "    }",
          "    Thread.currentThread().setContextClassLoader(own);",
          "    System.out.println(\"isStarted: \" + sub.isStarted());",
          "    sub.close();",
          "    System.out.println(\"closed\");",
          "    sub.start();",
          "    System.out.println(\"restarted: \" + sub.isStarted());",
          "    sub.close();",
          "    MainInterpreter.getInstance().close();",
          "    System.out.println(\"main closed\");",
          "  }",
          "}",
          "");

  @Test(timeOut = 120000)
  public void testFailedSubinterpreterStartIsUndone() throws Exception
  {
    String out = runChild(CHILD_FAILED_START);
    if (out.contains("skip"))
      throw new org.testng.SkipException("Subinterpreters not supported");
    assertFalse(out.contains("started\n"), out);
    assertTrue(out.contains("isStarted: false"), out);
    assertTrue(out.contains("restarted: true"), out);
    assertTrue(out.contains("main closed"), out);
  }

  private static final String CHILD_CLOSE_INSIDE = String.join("\n",
          "import org.jpype.*;",
          "public class Child {",
          "  public static void main(String[] args) throws Exception {",
          "    MainInterpreter main = MainInterpreter.getInstance();",
          "    main.start();",
          "    Script script = new Script(main);",
          "    script.exec(\"import jpype, jpype.imports, java.lang\\n\"",
          "        + \"class Hook:\\n\"",
          "        + \"    def run(self):\\n\"",
          "        + \"        print('hook: ran', flush=True)\\n\"",
          "        + \"java.lang.Runtime.getRuntime().addShutdownHook(java.lang.Thread(jpype.JProxy('java.lang.Runnable', inst=Hook())))\\n\");",
          "    SubInterpreter sub = new SubInterpreter();",
          "    try { sub.start(); }",
          "    catch (RuntimeException ex) {",
          "      if (String.valueOf(ex.getMessage()).contains(\"Subinterpreters not supported\")) { System.out.println(\"skip\"); System.exit(0); }",
          "      throw ex;",
          "    }",
          "    Script subScript = new Script(sub);",
          "    String close = \"import jpype\\n\"",
          "        + \"try:\\n\"",
          "        + \"    jpype.JClass('org.jpype.MainInterpreter').getInstance().close()\\n\"",
          "        + \"    err = ''\\n\"",
          "        + \"except Exception as e:\\n\"",
          "        + \"    err = str(e)\\n\";",
          "    script.exec(close);",
          "    System.out.println(\"from main: \" + script.eval(\"err\"));",
          "    subScript.exec(close);",
          "    System.out.println(\"from sub: \" + subScript.eval(\"err\"));",
          "    System.out.println(\"sub alive: \" + subScript.eval(\"1 + 1\"));",
          "    System.out.println(\"main alive: \" + script.eval(\"2 + 2\"));",
          "    System.out.flush();",
          "    main.close();",
          "    System.out.println(\"closed\");",
          "  }",
          "}",
          "");

  @Test(timeOut = 120000)
  public void testCloseFromInsideChangesNothing() throws Exception
  {
    // A refused close leaves the subinterpreters open and the shutdown
    // hooks for the real close.
    String out = runChild(CHILD_CLOSE_INSIDE);
    if (out.contains("skip"))
      throw new org.testng.SkipException("Subinterpreters not supported");
    assertTrue(out.contains("from main: java.lang.IllegalStateException: Python interpreter cannot be closed from a call running in it"), out);
    assertTrue(out.contains("from sub: java.lang.IllegalStateException: Python interpreter cannot be closed from a call running in it"), out);
    assertTrue(out.contains("sub alive: 2"), out);
    assertTrue(out.contains("main alive: 4"), out);
    int hook = out.indexOf("hook: ran");
    assertTrue(hook > out.indexOf("main alive"), out);
    assertEquals(out.indexOf("hook: ran", hook + 1), -1, out);
    assertTrue(out.contains("closed"), out);
  }

  private static final String CHILD_START_WHILE_CLOSING = String.join("\n",
          "import org.jpype.*;",
          "public class Child {",
          "  public static void main(String[] args) throws Exception {",
          "    MainInterpreter main = MainInterpreter.getInstance();",
          "    main.start();",
          "    try { SubInterpreter probe = new SubInterpreter(); probe.start(); probe.close(); }",
          "    catch (RuntimeException ex) {",
          "      if (String.valueOf(ex.getMessage()).contains(\"Subinterpreters not supported\")) { System.out.println(\"skip\"); System.exit(0); }",
          "      throw ex;",
          "    }",
          "    // The hook starts a subinterpreter while main is closing.",
          "    new Script(main).exec(\"import jpype, jpype.imports, java.lang\\n\"",
          "        + \"class Hook:\\n\"",
          "        + \"    def run(self):\\n\"",
          "        + \"        s = jpype.JClass('org.jpype.SubInterpreter')()\\n\"",
          "        + \"        s.start()\\n\"",
          "        + \"        print('hook: started', flush=True)\\n\"",
          "        + \"java.lang.Runtime.getRuntime().addShutdownHook(java.lang.Thread(jpype.JProxy('java.lang.Runnable', inst=Hook())))\\n\");",
          "    main.close();",
          "    System.out.println(\"closed\");",
          "    try { new SubInterpreter().start(); System.out.println(\"after: started\"); }",
          "    catch (IllegalStateException ex) { System.out.println(\"after: \" + ex.getMessage()); }",
          "  }",
          "}",
          "");

  @Test(timeOut = 120000)
  public void testSubinterpreterStartedWhileClosingIsClosed() throws Exception
  {
    String out = runChild(CHILD_START_WHILE_CLOSING);
    if (out.contains("skip"))
      throw new org.testng.SkipException("Subinterpreters not supported");
    assertTrue(out.contains("hook: started"), out);
    assertTrue(out.contains("closed"), out);
    assertTrue(out.contains("after: Python interpreter is closed"), out);
  }

  private static final String CHILD_EXIT_STUCK_SUB = String.join("\n",
          "import org.jpype.*;",
          "public class Child {",
          "  public static void main(String[] args) throws Exception {",
          "    MainInterpreter.getInstance().start();",
          "    SubInterpreter sub = new SubInterpreter();",
          "    try { sub.start(); }",
          "    catch (RuntimeException ex) {",
          "      if (String.valueOf(ex.getMessage()).contains(\"Subinterpreters not supported\")) { System.out.println(\"skip\"); System.exit(0); }",
          "      throw ex;",
          "    }",
          "    Script subScript = new Script(sub);",
          "    subScript.exec(\"import threading, time\\nstarted = threading.Event()\");",
          "    Thread busy = new Thread(() -> subScript.exec(\"started.set()\\nwhile True: time.sleep(0.05)\"));",
          "    busy.setDaemon(true);",
          "    busy.start();",
          "    while (!\"True\".equals(String.valueOf(subScript.eval(\"started.is_set()\")))) Thread.sleep(10);",
          "    System.out.println(\"exiting\");",
          "    System.out.flush();",
          "    System.exit(5);",
          "  }",
          "}",
          "");

  @Test(timeOut = 120000)
  public void testExitWithStuckSubinterpreterDoesNotAbort() throws Exception
  {
    // At exit a subinterpreter whose call never returns is left open, so
    // Python is not finalized; the JVM still exits with its own status.
    Process p = startChild(CHILD_EXIT_STUCK_SUB);
    try
    {
      String out = new String(p.getInputStream().readAllBytes(), StandardCharsets.UTF_8);
      assertTrue(p.waitFor(90, TimeUnit.SECONDS), out);
      if (out.contains("skip"))
        throw new org.testng.SkipException("Subinterpreters not supported");
      assertTrue(out.contains("exiting"), out);
      assertFalse(out.contains("Fatal Python error"), out);
      assertEquals(p.exitValue(), 5, out);
    } finally
    {
      p.destroyForcibly();
    }
  }

  private static final String CHILD_CONCURRENT_CLOSE = String.join("\n",
          "import org.jpype.*;",
          "public class Child {",
          "  public static void main(String[] args) throws Exception {",
          "    MainInterpreter main = MainInterpreter.getInstance();",
          "    main.start();",
          "    // The hook calls Python again from a new Java thread after a while.",
          "    new Script(main).exec(\"import jpype, jpype.imports, java.lang, time\\n\"",
          "        + \"class Inner:\\n\"",
          "        + \"    def run(self):\\n\"",
          "        + \"        print('inner: ran', flush=True)\\n\"",
          "        + \"class Hook:\\n\"",
          "        + \"    def run(self):\\n\"",
          "        + \"        print('hook: running', flush=True)\\n\"",
          "        + \"        time.sleep(1)\\n\"",
          "        + \"        t = java.lang.Thread(jpype.JProxy('java.lang.Runnable', inst=Inner()))\\n\"",
          "        + \"        t.start()\\n\"",
          "        + \"        t.join()\\n\"",
          "        + \"java.lang.Runtime.getRuntime().addShutdownHook(java.lang.Thread(jpype.JProxy('java.lang.Runnable', inst=Hook())))\\n\");",
          "    Thread first = new Thread(main::close);",
          "    first.start();",
          "    Thread.sleep(300);",
          "    main.close();",
          "    first.join();",
          "    System.out.println(\"closed\");",
          "  }",
          "}",
          "");

  @Test(timeOut = 120000)
  public void testSecondCloseWaitsForTheFirst() throws Exception
  {
    // A second close does not refuse calls the first close's shutdown
    // hooks still make.
    String out = runChild(CHILD_CONCURRENT_CLOSE);
    assertTrue(out.contains("hook: running"), out);
    assertTrue(out.contains("inner: ran"), out);
    assertTrue(out.contains("closed"), out);
  }

  private static final String CHILD_PYTHON_THREAD_CLOSE = String.join("\n",
          "import org.jpype.*;",
          "public class Child {",
          "  public static void main(String[] args) throws Exception {",
          "    MainInterpreter main = MainInterpreter.getInstance();",
          "    main.start();",
          "    Script script = new Script(main);",
          "    script.exec(\"import jpype, threading, time\\n\"",
          "        + \"def attempt(label, delay):\\n\"",
          "        + \"    time.sleep(delay)\\n\"",
          "        + \"    try:\\n\"",
          "        + \"        jpype.JClass('org.jpype.MainInterpreter').getInstance().close()\\n\"",
          "        + \"        print(label + ': closed', flush=True)\\n\"",
          "        + \"    except Exception as e:\\n\"",
          "        + \"        print(label + ': ' + str(e), flush=True)\\n\"",
          "        + \"t = threading.Thread(target=attempt, args=('idle', 0))\\n\"",
          "        + \"t.start()\\n\"",
          "        + \"t.join()\\n\");",
          "    System.out.println(\"alive: \" + script.eval(\"2 + 2\"));",
          "    // Still sleeping when close() runs, so finalizing waits for it.",
          "    script.exec(\"threading.Thread(target=attempt, args=('finalizing', 1)).start()\\n\");",
          "    main.close();",
          "    System.out.println(\"closed\");",
          "  }",
          "}",
          "");

  @Test(timeOut = 120000)
  public void testCloseFromPythonThreadIsRefused() throws Exception
  {
    // A thread Python started is running in the interpreter, as a call
    // from Java is: closing from it is refused, also while finalizing
    // waits for that thread to end.
    String out = runChild(CHILD_PYTHON_THREAD_CLOSE);
    assertTrue(out.contains("idle: java.lang.IllegalStateException: Python interpreter cannot be closed from a call running in it"), out);
    assertTrue(out.contains("alive: 4"), out);
    assertTrue(out.contains("finalizing: java.lang.IllegalStateException: Python interpreter cannot be closed from a call running in it"), out);
    assertTrue(out.contains("closed"), out);
  }

  private static final String CHILD_ATEXIT_USES_JAVA = String.join("\n",
          "import org.jpype.*;",
          "public class Child {",
          "  static final String ATEXIT = \"import atexit, jpype\\n\"",
          "      + \"def late():\\n\"",
          "      + \"    try:\\n\"",
          "      + \"        print(LABEL + ' atexit:', jpype.JClass(CLASS)().size(), flush=True)\\n\"",
          "      + \"    except BaseException as e:\\n\"",
          "      + \"        print(LABEL + ' atexit failed:', type(e).__name__, e, flush=True)\\n\"",
          "      + \"atexit.register(late)\\n\";",
          "  public static void main(String[] args) throws Exception {",
          "    MainInterpreter main = MainInterpreter.getInstance();",
          "    main.start();",
          "    new Script(main).exec(\"LABEL = 'main'\\nCLASS = 'java.util.concurrent.ConcurrentSkipListSet'\\n\" + ATEXIT);",
          "    // An executor left open: its workers stop when Python exits.",
          "    new Script(main).exec(\"from concurrent.futures import ThreadPoolExecutor\\npool = ThreadPoolExecutor(2)\\npool.submit(int).result()\\n\");",
          "    SubInterpreter sub = new SubInterpreter();",
          "    try {",
          "      sub.start();",
          "      new Script(sub).exec(\"LABEL = 'sub'\\nCLASS = 'java.util.concurrent.ConcurrentLinkedDeque'\\n\" + ATEXIT);",
          "      sub.close();",
          "    } catch (RuntimeException ex) {",
          "      if (!String.valueOf(ex.getMessage()).contains(\"Subinterpreters not supported\")) throw ex;",
          "      System.out.println(\"skip\");",
          "    }",
          "    main.close();",
          "    System.out.println(\"closed\");",
          "  }",
          "}",
          "");

  @Test(timeOut = 120000)
  public void testAtexitMayUseJava() throws Exception
  {
    // Python's atexit functions run before Java is detached, so they may
    // use Java, including a class not used before.
    String out = runChild(CHILD_ATEXIT_USES_JAVA);
    assertTrue(out.contains("main atexit: 0"), out);
    if (!out.contains("skip"))
      assertTrue(out.contains("sub atexit: 0"), out);
    assertTrue(out.contains("closed"), out);
  }

  private static final String CHILD_MAIN_CALL_IN_SUB_CALL = String.join("\n",
          "import org.jpype.*;",
          "public class Child {",
          "  static Script MAIN;",
          "  public static class Hop implements java.util.function.Supplier<String> {",
          "    public String get() { return String.valueOf(MAIN.eval(\"where()\")); }",
          "  }",
          "  public static void main(String[] args) throws Exception {",
          "    MainInterpreter main = MainInterpreter.getInstance();",
          "    main.start();",
          "    MAIN = new Script(main);",
          "    MAIN.exec(\"import sys\\nMAIN_MODULES = sys.modules\\n\"",
          "        + \"def where():\\n\"",
          "        + \"    import sys\\n\"",
          "        + \"    return 'main' if sys.modules is MAIN_MODULES else 'sub'\\n\");",
          "    System.getProperties().put(\"jpype.test.hop\", new Hop());",
          "    String probe = \"import java.lang\\nresult = str(java.lang.System.getProperties().get('jpype.test.hop').get())\\n\";",
          "    SubInterpreter shared = new SubInterpreter();",
          "    try { shared.start(); }",
          "    catch (RuntimeException ex) {",
          "      if (String.valueOf(ex.getMessage()).contains(\"Subinterpreters not supported\")) { System.out.println(\"skip\"); System.exit(0); }",
          "      throw ex;",
          "    }",
          "    Script s = new Script(shared);",
          "    s.exec(\"import jpype.imports\\n\" + probe);",
          "    System.out.println(\"shared: \" + s.eval(\"result\"));",
          "    shared.close();",
          "    SubInterpreter own;",
          "    try { own = SubInterpreterBuilder.ownGil().start(); }",
          "    catch (RuntimeException ex) { System.out.println(\"own: skip \" + ex.getMessage()); own = null; }",
          "    if (own != null) {",
          "      Script o = new Script(own);",
          "      o.exec(\"import jpype.imports\\n\" + probe);",
          "      System.out.println(\"own: \" + o.eval(\"result\"));",
          "      own.close();",
          "    }",
          "    main.close();",
          "    System.out.println(\"closed\");",
          "  }",
          "}",
          "");

  @Test(timeOut = 120000)
  public void testMainCallInsideSubinterpreterCallRunsInMain() throws Exception
  {
    // Java code called from a subinterpreter calls the main interpreter on
    // the same thread: that call runs in main, not in the subinterpreter.
    String out = runChild(CHILD_MAIN_CALL_IN_SUB_CALL);
    if (out.contains("skip"))
      throw new org.testng.SkipException("Subinterpreters not supported");
    assertTrue(out.contains("shared: main"), out);
    if (!out.contains("own: skip"))
      assertTrue(out.contains("own: main"), out);
    assertTrue(out.contains("closed"), out);
  }

  private static final String CHILD_SYSTEM_EXIT_FROM_PYTHON = String.join("\n",
          "import org.jpype.*;",
          "public class Child {",
          "  public static void main(String[] args) throws Exception {",
          "    MainInterpreter.getInstance().start();",
          "    new Script(MainInterpreter.getInstance()).exec(\"import atexit, sys, jpype, jpype.imports, java.lang\\n\"",
          "        + \"atexit.register(lambda: print('atexit: ran', flush=True))\\n\"",
          "        + \"sys.stdout.write('buffered\\\\n')\\n\"",
          "        + \"java.lang.System.exit(7)\\n\");",
          "  }",
          "}",
          "");

  @Test(timeOut = 120000)
  public void testSystemExitFromPythonFinalizesPython() throws Exception
  {
    // The call that runs System.exit() never returns; exit does not wait
    // for it, and Python's exit still runs: atexit, buffered output.
    long start = System.nanoTime();
    Process p = startChild(CHILD_SYSTEM_EXIT_FROM_PYTHON);
    try
    {
      String out = new String(p.getInputStream().readAllBytes(), StandardCharsets.UTF_8);
      assertTrue(p.waitFor(60, TimeUnit.SECONDS), out);
      long millis = TimeUnit.NANOSECONDS.toMillis(System.nanoTime() - start);
      assertTrue(out.contains("buffered"), out);
      assertTrue(out.contains("atexit: ran"), out);
      assertEquals(p.exitValue(), 7, out);
      assertTrue(millis < 8000, "exit took " + millis + " ms\n" + out);
    } finally
    {
      p.destroyForcibly();
    }
  }

  private static final String CHILD_VERSION_MISMATCH = String.join("\n",
          "import org.jpype.*;",
          "public class Child {",
          "  public static void main(String[] args) throws Exception {",
          "    try { MainInterpreter.getInstance().start(); System.out.println(\"started\"); }",
          "    catch (LinkageError ex) { System.out.println(\"refused: \" + ex.getMessage()); }",
          "  }",
          "}",
          "");

  @Test(timeOut = 120000)
  public void testNativeVersionMustMatchMajorMinor() throws Exception
  {
    // A native module whose major.minor differs from the jar's, newer or
    // older, is refused before Python starts.
    for (String version : new String[]{"999.0.0", "0.1.0"})
    {
      String out = runChild(CHILD_VERSION_MISMATCH, "-Djpype.version=" + version);
      assertTrue(out.contains("refused: JPype native module version " + version + " does not match"), out);
    }
  }

  private static final String CHILD_CONCURRENT_SUBS = String.join("\n",
          "import org.jpype.*;",
          "import java.util.*;",
          "import java.util.concurrent.*;",
          "public class Child {",
          "  public static void main(String[] args) throws Exception {",
          "    MainInterpreter main = MainInterpreter.getInstance();",
          "    main.start();",
          "    Script ms = new Script(main);",
          "    ms.exec(\"import types\\n\"",
          "        + \"def subclassable():\\n\"",
          "        + \"    try:\\n\"",
          "        + \"        type('X', (types.FunctionType,), {})\\n\"",
          "        + \"        return True\\n\"",
          "        + \"    except TypeError:\\n\"",
          "        + \"        return False\\n\");",
          "    ExecutorService ex = Executors.newFixedThreadPool(6);",
          "    for (int r = 0; r < 8; r++) {",
          "      CyclicBarrier barrier = new CyclicBarrier(6);",
          "      List<Future<SubInterpreter>> fs = new ArrayList<>();",
          "      for (int i = 0; i < 6; i++)",
          "        fs.add(ex.submit(() -> { barrier.await(); return SubInterpreterBuilder.ownGil().start(); }));",
          "      for (Future<SubInterpreter> f : fs) {",
          "        try { f.get().close(); }",
          "        catch (ExecutionException e) {",
          "          if (String.valueOf(e.getCause()).contains(\"Subinterpreters not supported\")) { System.out.println(\"skip\"); System.exit(0); }",
          "          System.out.println(\"start failed: \" + e.getCause());",
          "        }",
          "      }",
          "      if (ms.eval(\"subclassable()\").toString().equals(\"True\")) {",
          "        System.out.println(\"function left subclassable after round \" + r);",
          "        break;",
          "      }",
          "    }",
          "    ex.shutdown();",
          "    System.out.println(\"done\");",
          "    System.exit(0);",
          "  }",
          "}",
          "");

  @Test(timeOut = 120000)
  public void testConcurrentSubinterpreterStarts() throws Exception
  {
    // Interpreters with their own GIL start at the same time; each module
    // init briefly makes the shared function type subclassable, which must
    // neither leak to the whole process nor make another init fail.
    String out = runChild(CHILD_CONCURRENT_SUBS);
    if (out.contains("skip"))
      throw new org.testng.SkipException("Subinterpreters not supported");
    assertTrue(out.contains("done"), out);
    assertFalse(out.contains("start failed"), out);
    assertFalse(out.contains("left subclassable"), out);
  }

  // The child exits the JVM without closing Python: Python is closed at
  // exit, after the shutdown hooks Python registered.
  private static final String CHILD_EXIT = String.join("\n",
          "import org.jpype.*;",
          "public class Child {",
          "  public static void main(String[] args) throws Exception {",
          "    MainInterpreter main = MainInterpreter.getInstance();",
          "    main.start();",
          "    new Script(main).exec(\"import atexit, jpype, jpype.imports, java.lang\\n\"",
          "        + \"atexit.register(lambda: print('atexit: ran', flush=True))\\n\"",
          "        + \"class Hook:\\n\"",
          "        + \"    def run(self):\\n\"",
          "        + \"        print('hook: ran', flush=True)\\n\"",
          "        + \"hook = jpype.JProxy('java.lang.Runnable', inst=Hook())\\n\"",
          "        + \"java.lang.Runtime.getRuntime().addShutdownHook(java.lang.Thread(hook))\\n\");",
          "    System.exit(3);",
          "  }",
          "}",
          "");

  @Test(timeOut = 120000)
  public void testExitWithoutClose() throws Exception
  {
    Process p = startChild(CHILD_EXIT);
    String out = new String(p.getInputStream().readAllBytes(), StandardCharsets.UTF_8);
    assertTrue(p.waitFor(60, TimeUnit.SECONDS), out);
    assertEquals(p.exitValue(), 3, out);
    int hook = out.indexOf("hook: ran");
    int atexit = out.indexOf("atexit: ran");
    assertTrue(hook >= 0 && atexit > hook, out);
  }

  // The JVM owns SIGINT and SIGTERM when it hosts Python: they stop it as
  // they would without Python, whether Python is running or closed.
  private static final String CHILD_SIGNAL = String.join("\n",
          "import org.jpype.*;",
          "public class Child {",
          "  public static void main(String[] args) throws Exception {",
          "    MainInterpreter main = MainInterpreter.getInstance();",
          "    main.start();",
          "    if (args[0].equals(\"close\"))",
          "      main.close();",
          "    System.out.println(\"ready\");",
          "    System.out.flush();",
          "    Thread.sleep(60000);",
          "  }",
          "}",
          "");

  @Test(timeOut = 300000)
  public void testSignalsStopTheJvm() throws Exception
  {
    if (File.separatorChar == '\\')
      throw new SkipException("POSIX signals");
    for (String mode : new String[]{"open", "close"})
    {
      for (String signal : new String[]{"INT", "TERM"})
      {
        // A process started with SIGINT ignored (a background job) passes
        // that on, and the JVM keeps it ignored.
        if (signal.equals("INT") && sigintIgnored())
          continue;
        Process p = startChild(CHILD_SIGNAL, mode);
        BufferedReader reader = new BufferedReader(new InputStreamReader(p.getInputStream(), StandardCharsets.UTF_8));
        StringBuilder out = new StringBuilder();
        String line;
        while ((line = reader.readLine()) != null && !line.equals("ready"))
          out.append(line).append('\n');
        assertEquals(line, "ready", out.toString());
        new ProcessBuilder("kill", "-" + signal, Long.toString(p.pid())).start().waitFor();
        assertTrue(p.waitFor(30, TimeUnit.SECONDS), mode + " " + signal + " did not stop the JVM");
        reader.lines().forEach(l -> out.append(l).append('\n'));
        // 128 + signal number, as for a JVM without Python.
        assertEquals(p.exitValue(), signal.equals("INT") ? 130 : 143, mode + " " + signal + "\n" + out);
      }
    }
  }

  private static boolean sigintIgnored() throws Exception
  {
    Path status = Paths.get("/proc/self/status");
    if (!Files.exists(status))
      return false;
    for (String line : Files.readAllLines(status))
    {
      if (line.startsWith("SigIgn:"))
        return (Long.parseLong(line.substring(7).trim(), 16) & (1L << 1)) != 0;
    }
    return false;
  }

  private static Process startChild(String source, String... args) throws Exception
  {
    return startChild(source, java.util.Collections.emptyList(), args);
  }

  private static Process startChild(String source, List<String> jvmArgs, String... args) throws Exception
  {
    Path dir = Files.createTempDirectory("jpype-close");
    Path child = dir.resolve("Child.java");
    Files.write(child, source.getBytes(StandardCharsets.UTF_8));
    child.toFile().deleteOnExit();
    dir.toFile().deleteOnExit();
    String jar = Paths.get(MainInterpreter.class.getProtectionDomain()
            .getCodeSource().getLocation().toURI()).toString();

    List<String> cmd = new ArrayList<>();
    cmd.add(System.getProperty("java.home") + File.separator + "bin" + File.separator + "java");
    cmd.add("--enable-native-access=org.jpype");
    cmd.add("--module-path=" + jar);
    cmd.add("--add-modules=org.jpype");
    for (Map.Entry<Object, Object> e : System.getProperties().entrySet())
    {
      String key = e.getKey().toString();
      if (key.startsWith("python.") || key.startsWith("jpype.") || key.startsWith("org.jpype."))
        cmd.add("-D" + key + "=" + e.getValue());
    }
    // After the copied properties, so the test's own take precedence.
    cmd.addAll(jvmArgs);
    cmd.add(child.toString());
    cmd.addAll(java.util.Arrays.asList(args));
    return new ProcessBuilder(cmd).redirectErrorStream(true).start();
  }

  private static String runChild(String source, String... jvmArgs) throws Exception
  {
    Process p = startChild(source, java.util.Arrays.asList(jvmArgs));
    try
    {
      // Read on another thread so a hung child can't block this one.
      java.util.concurrent.CompletableFuture<String> output = java.util.concurrent.CompletableFuture.supplyAsync(() ->
      {
        try
        {
          return new String(p.getInputStream().readAllBytes(), StandardCharsets.UTF_8);
        } catch (java.io.IOException ex)
        {
          return ex.toString();
        }
      });
      boolean exited = p.waitFor(60, TimeUnit.SECONDS);
      if (!exited)
        p.destroyForcibly().waitFor(10, TimeUnit.SECONDS);
      String out = output.get(10, TimeUnit.SECONDS);
      assertTrue(exited, "child did not exit:\n" + out);
      assertEquals(p.exitValue(), 0, out);
      return out;
    } finally
    {
      p.destroyForcibly();
    }
  }
}
