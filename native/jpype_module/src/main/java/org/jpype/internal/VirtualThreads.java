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
package org.jpype.internal;

import java.lang.invoke.MethodHandle;
import java.lang.invoke.MethodHandles;
import java.lang.invoke.MethodType;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Calls into Python from virtual threads.
 *
 * <p>
 * A call into Python may wait for the GIL and runs in native code, both of
 * which hold the virtual thread's carrier: a few such calls stop every other
 * virtual thread. So a virtual thread hands its call to a platform worker
 * thread and parks until it is done. Callbacks from Python into Java during
 * that call run on the worker.</p>
 *
 * <p>
 * The pool has {@code jpype.virtual.max_threads} workers (default 64); more
 * calls wait for a free one.</p>
 */
public final class VirtualThreads
{

  /**
   * A call into Python.
   */
  public interface Call
  {
    Object call() throws Throwable;
  }

  // Thread.isVirtual(), Java 21 and later.
  private static final MethodHandle IS_VIRTUAL = findIsVirtual();

  private static MethodHandle findIsVirtual()
  {
    try
    {
      return MethodHandles.publicLookup().findVirtual(Thread.class, "isVirtual", MethodType.methodType(boolean.class));
    } catch (ReflectiveOperationException ex)
    {
      return null;
    }
  }

  private VirtualThreads()
  {
  }

  /**
   * Whether a thread is a virtual thread.
   *
   * @param thread is the thread.
   * @return true if it is.
   */
  public static boolean isVirtual(Thread thread)
  {
    if (IS_VIRTUAL == null)
      return false;
    try
    {
      return (boolean) IS_VIRTUAL.invokeExact(thread);
    } catch (Throwable ex)
    {
      return false;
    }
  }

  /**
   * Whether the calling thread may keep a Python thread state between its
   * calls: not a virtual thread, which shares its OS thread, nor a worker,
   * which serves many virtual threads.
   *
   * @return true if it may.
   */
  static boolean keepsThreadState()
  {
    Thread thread = Thread.currentThread();
    return !(thread instanceof Worker) && !isVirtual(thread);
  }

  /**
   * Runs a call into Python on a worker thread and waits for it.
   *
   * <p>
   * The wait cannot be interrupted, since the call uses the caller's
   * arguments until it is done; an interrupt is kept for the caller.</p>
   *
   * @param call is the call.
   * @return what the call returned.
   * @throws Throwable what the call threw.
   */
  public static Object handoff(Call call) throws Throwable
  {
    CompletableFuture<Object> future = new CompletableFuture<>();
    Pool.INSTANCE.execute(() ->
    {
      try
      {
        future.complete(call.call());
      } catch (Throwable ex)
      {
        future.completeExceptionally(ex);
      }
    });
    boolean interrupted = Thread.interrupted();
    try
    {
      return future.join();
    } catch (CompletionException ex)
    {
      throw ex.getCause();
    } finally
    {
      if (interrupted || Thread.interrupted())
        Thread.currentThread().interrupt();
    }
  }

  private static class Pool
  {
    static final ExecutorService INSTANCE;

    static
    {
      int max = Integer.getInteger("jpype.virtual.max_threads", 64);
      ThreadPoolExecutor pool = new ThreadPoolExecutor(max, max, 60L, TimeUnit.SECONDS,
              new LinkedBlockingQueue<>(), Worker::new);
      pool.allowCoreThreadTimeOut(true);
      INSTANCE = pool;
    }
  }

  private static class Worker extends Thread
  {
    private static final AtomicInteger COUNT = new AtomicInteger();

    Worker(Runnable task)
    {
      super(task, "JPype-Python-Worker-" + COUNT.incrementAndGet());
      setDaemon(true);
    }
  }
}
