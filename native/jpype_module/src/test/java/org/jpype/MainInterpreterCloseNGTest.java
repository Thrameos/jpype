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

import java.io.File;
import java.lang.reflect.Constructor;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.TimeUnit;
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
          "    sub.start();",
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

  private static String runChild(String source) throws Exception
  {
    Path dir = Files.createTempDirectory("jpype-close");
    Path child = dir.resolve("Child.java");
    Files.write(child, source.getBytes(StandardCharsets.UTF_8));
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
    cmd.add(child.toString());

    try
    {
      Process p = new ProcessBuilder(cmd).redirectErrorStream(true).start();
      String out = new String(p.getInputStream().readAllBytes(), StandardCharsets.UTF_8);
      assertTrue(p.waitFor(60, TimeUnit.SECONDS), out);
      assertEquals(p.exitValue(), 0, out);
      return out;
    } finally
    {
      Files.delete(child);
      Files.delete(dir);
    }
  }
}
