/*
 *  Licensed under the Apache License, Version 2.0 (the "License"); you may not
 *  use this file except in compliance with the License. You may obtain a copy of
 *  the License at
 *
 *  http://www.apache.org/licenses/LICENSE-2.0
 *
 *  Unless required by applicable law or agreed to in writing, software
 *  distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
 *  WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
 *  License for the specific language governing permissions and limitations under
 *  the License.
 *
 *  See NOTICE file for details.
 */
package org.jpype;

import static org.testng.Assert.*;
import org.testng.SkipException;
import org.testng.annotations.Test;

import python.lang.PyTestHarness;

import java.util.concurrent.CountDownLatch;

/**
 * A Java thread keeps one Python thread state for all its calls into the
 * main interpreter, so per-thread Python state lasts between them, and the
 * thread state is freed when the thread ends.
 */
public class ThreadStateNGTest extends PyTestHarness
{
  private static void skipOnWindows()
  {
    if (System.getProperty("os.name").startsWith("Windows"))
      throw new SkipException("Windows uses a new thread state for each call");
  }

  private static void run(Runnable action) throws InterruptedException
  {
    Thread thread = new Thread(action);
    thread.start();
    thread.join();
  }

  @Test(timeOut = 60_000)
  public void testThreadLocalLastsBetweenCalls() throws Exception
  {
    skipOnWindows();
    context.exec("import threading\n_ts_local = threading.local()\n");
    String[] seen = new String[2];
    run(() ->
    {
      context.exec("_ts_local.x = 'kept'");
      seen[0] = context.eval("getattr(_ts_local, 'x', 'lost')").toString();
    });
    assertEquals(seen[0], "kept");
    // Each thread has its own.
    run(() -> seen[1] = context.eval("getattr(_ts_local, 'x', 'none')").toString());
    assertEquals(seen[1], "none");
  }

  @Test(timeOut = 60_000)
  public void testThreadStateFreedWhenThreadEnds() throws Exception
  {
    skipOnWindows();
    context.exec("import threading, weakref, gc\n"
            + "_ts_local2 = threading.local()\n"
            + "class _TsBox: pass\n"
            + "_ts_refs = []\n"
            + "def _ts_put():\n"
            + "    b = _TsBox()\n"
            + "    _ts_local2.b = b\n"
            + "    _ts_refs.append(weakref.ref(b))\n"
            + "def _ts_alive():\n"
            + "    gc.collect()\n"
            + "    return sum(r() is not None for r in _ts_refs)\n");
    for (int i = 0; i < 4; i++)
      run(() -> context.eval("_ts_put()"));
    // The thread state goes when the OS thread exits, just after join().
    long deadline = System.nanoTime() + 20_000_000_000L;
    int alive;
    while ((alive = Integer.parseInt(context.eval("_ts_alive()").toString())) != 0
            && System.nanoTime() < deadline)
      Thread.sleep(50);
    assertEquals(alive, 0, "the thread-local values of ended threads were not released");
  }

  @Test(timeOut = 60_000)
  public void testVirtualThreadsDoNotShareThreadState() throws Exception
  {
    java.lang.reflect.Method ofVirtual;
    try
    {
      ofVirtual = Thread.class.getMethod("ofVirtual");
    } catch (NoSuchMethodException ex)
    {
      throw new SkipException("needs Java 21");
    }
    context.exec("import threading\n_ts_local3 = threading.local()\n");
    Object builder = ofVirtual.invoke(null);
    java.lang.reflect.Method start = Class.forName("java.lang.Thread$Builder").getMethod("start", Runnable.class);
    String[] seen = new String[1];
    ((Thread) start.invoke(builder, (Runnable) () -> context.exec("_ts_local3.x = 'set'"))).join();
    ((Thread) start.invoke(builder, (Runnable) ()
            -> seen[0] = context.eval("getattr(_ts_local3, 'x', 'none')").toString())).join();
    assertEquals(seen[0], "none", "a virtual thread saw another's thread-local value");
  }

  @Test(timeOut = 60_000)
  public void testVirtualThreadCallRunsOnPlatformThread() throws Exception
  {
    java.lang.reflect.Method ofVirtual;
    try
    {
      ofVirtual = Thread.class.getMethod("ofVirtual");
    } catch (NoSuchMethodException ex)
    {
      throw new SkipException("needs Java 21");
    }
    // A virtual thread's call into Python is made by a platform thread,
    // where Python's callbacks into Java then run.
    python.lang.PyCallable call = (python.lang.PyCallable) context.eval("lambda f: f.get()");
    java.util.function.Supplier<Boolean> onVirtual
            = () -> org.jpype.internal.VirtualThreads.isVirtual(Thread.currentThread());
    String[] seen = new String[2];
    Object builder = ofVirtual.invoke(null);
    java.lang.reflect.Method start = Class.forName("java.lang.Thread$Builder").getMethod("start", Runnable.class);
    ((Thread) start.invoke(builder, (Runnable) () ->
    {
      seen[0] = String.valueOf(org.jpype.internal.VirtualThreads.isVirtual(Thread.currentThread()));
      seen[1] = call.call(onVirtual).toString();
    })).join();
    assertEquals(seen[0], "true");
    assertEquals(seen[1].toLowerCase(), "false", "Python ran on the virtual thread");
  }

  // A legacy and an own-GIL subinterpreter, or a skip where there are none.
  private static SubInterpreter startSub(boolean ownGil)
  {
    try
    {
      if (ownGil)
        return SubInterpreterBuilder.ownGil().start();
      SubInterpreter sub = new SubInterpreter();
      sub.start();
      return sub;
    } catch (RuntimeException ex)
    {
      if (ex.getMessage() != null && ex.getMessage().contains("Subinterpreters not supported"))
        throw new SkipException("needs Python 3.12", ex);
      throw ex;
    }
  }

  @Test(timeOut = 120_000)
  public void testSubinterpreterThreadLocalLastsBetweenCalls() throws Exception
  {
    skipOnWindows();
    for (boolean ownGil : new boolean[]{false, true})
    {
      SubInterpreter sub = startSub(ownGil);
      try
      {
        Script script = new Script(sub);
        script.exec("import threading\nloc = threading.local()\n");
        String[] seen = new String[2];
        run(() ->
        {
          script.exec("loc.x = 'kept'");
          seen[0] = script.eval("getattr(loc, 'x', 'lost')").toString();
        });
        assertEquals(seen[0], "kept", "ownGil=" + ownGil);
        run(() -> seen[1] = script.eval("getattr(loc, 'x', 'none')").toString());
        assertEquals(seen[1], "none", "ownGil=" + ownGil);
      } finally
      {
        sub.close();
      }
    }
  }

  @Test(timeOut = 120_000)
  public void testSubinterpreterThreadStateFreedWhenThreadEnds() throws Exception
  {
    skipOnWindows();
    for (boolean ownGil : new boolean[]{false, true})
    {
      SubInterpreter sub = startSub(ownGil);
      try
      {
        Script script = new Script(sub);
        script.exec("import threading, weakref, gc\n"
                + "loc = threading.local()\n"
                + "class Box: pass\n"
                + "refs = []\n"
                + "def put():\n"
                + "    b = Box()\n"
                + "    loc.b = b\n"
                + "    refs.append(weakref.ref(b))\n"
                + "def alive():\n"
                + "    gc.collect()\n"
                + "    return sum(r() is not None for r in refs)\n");
        for (int i = 0; i < 4; i++)
          run(() -> script.eval("put()"));
        long deadline = System.nanoTime() + 20_000_000_000L;
        int alive;
        while ((alive = Integer.parseInt(script.eval("alive()").toString())) != 0
                && System.nanoTime() < deadline)
          Thread.sleep(50);
        assertEquals(alive, 0, "ownGil=" + ownGil + ": thread-local values of ended threads were not released");
      } finally
      {
        sub.close();
      }
    }
  }

  @Test(timeOut = 120_000)
  public void testCloseSubinterpreterWhileThreadKeepsState() throws Exception
  {
    skipOnWindows();
    for (boolean ownGil : new boolean[]{false, true})
    {
      // Python ends a subinterpreter only from its last thread state:
      // closing frees those that live threads kept.
      SubInterpreter sub = startSub(ownGil);
      Script script = new Script(sub);
      script.exec("import threading\nloc = threading.local()\n");
      CountDownLatch called = new CountDownLatch(1);
      CountDownLatch closed = new CountDownLatch(1);
      Thread thread = new Thread(() ->
      {
        script.exec("loc.x = 'live'");
        called.countDown();
        try
        {
          closed.await();
        } catch (InterruptedException ex)
        {
          Thread.currentThread().interrupt();
        }
        // The main interpreter still works on this thread.
        context.eval("1 + 1");
      });
      thread.start();
      called.await();
      sub.close();
      closed.countDown();
      thread.join();
      assertEquals(context.eval("2 + 2").toString(), "4");
      String[] seen = new String[1];
      run(() -> seen[0] = context.eval("3 + 3").toString());
      assertEquals(seen[0], "6");
    }
  }
}
