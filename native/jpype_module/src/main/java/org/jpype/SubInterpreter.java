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

import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.logging.Level;
import java.util.logging.Logger;
import org.jpype.internal.NativeContext;
import org.jpype.internal.NativeLauncherControl;
import python.lang.PyBuiltIn;
import python.lang.PyObject;

/**
 * A PEP 684 subinterpreter running alongside {@link MainInterpreter} (or
 * another {@code SubInterpreter}) in the same JVM.
 *
 * <p>
 * Unlike {@link MainInterpreter}, this class is not a singleton. Each
 * instance owns its own Python interpreter, its own GIL, and its own set of
 * Java-side bindings (backend, installer, builtin) as per-instance fields
 * rather than statics, so multiple instances may be started and closed
 * independently without clobbering each other's state.</p>
 *
 * <p>
 * Requires Python 3.12+ (built with PEP 684 support); {@link #start} throws
 * on older interpreters.</p>
 */
public class SubInterpreter implements Interpreter
{

  final static Logger LOGGER = Logger.getLogger(SubInterpreter.class.getName());

  private NativeContext context;
  private Backend backend;
  private Installer installer;
  private PyBuiltIn builtin;
  private volatile boolean terminated = false;

  // Subinterpreters started and not yet closed; MainInterpreter.close()
  // closes them first, since Python can't finalize while any remain.
  private static final Set<SubInterpreter> OPEN = ConcurrentHashMap.newKeySet();

  static List<SubInterpreter> open()
  {
    return new ArrayList<>(OPEN);
  }

  /**
   * Checks that the calling thread is not inside a call into any open
   * subinterpreter.
   */
  static void checkNotInCall()
  {
    for (SubInterpreter sub : OPEN)
      sub.context.checkNotInCall();
  }

  private final java.util.concurrent.locks.ReentrantLock closeLock = new java.util.concurrent.locks.ReentrantLock();

  /**
   * Python object used to signal interpreter shutdown.
   */
  public PyObject stop = null;

  /**
   * Returns the backend used to interact with Python.
   *
   * @return The {@link Backend} instance.
   */
  public Backend getBackend()
  {
    return backend;
  }

  /**
   * Sets the backend used to interact with Python.
   *
   * <p>
   * Called back from {@code _jbridge.py} during {@link #start}, once the
   * subinterpreter's own {@code _jpype} module has finished initializing.</p>
   *
   * @param ctx
   * @param entry The {@link Backend} instance to set.
   */
  public void setBackend(NativeContext ctx, Backend entry)
  {
    if (backend != null)
      throw new RuntimeException("Backend reconfigured");
    LOGGER.log(Level.FINE, "Backend installed");
    backend = entry;
    this.context = ctx;
    this.builtin = new InterpreterBuiltIn(ctx, backend);
    // The builtins first: converting object() builds the proxy type for
    // plain Python objects, which keeps the builtins it sees.
    ctx.setBuiltIn(this.builtin);
    stop = backend.object();
    // When Java hosts Python, closing the main interpreter at JVM exit
    // closes this one first; it needs no exit hook of its own.
    if (MainInterpreter.getInstance().isJava())
      ctx.setExitAction(null);
  }

  /**
   * Returns the SPI installer used to register Python-class/interface
   * bindings and provider mini-backends.
   *
   * @return The {@link Installer} instance.
   */
  public Installer getInstaller()
  {
    return installer;
  }

  /**
   * Sets the SPI installer and immediately drives eager SPI registration
   * ({@link SpiLoader#load}) against this subinterpreter's own
   * {@link Installer} instance (not shared with {@link MainInterpreter} or
   * any other subinterpreter).
   *
   * @param installer The {@link Installer} instance to set.
   */
  public void setInstaller(Installer installer)
  {
    if (this.installer != null)
      throw new RuntimeException("Installer reconfigured");
    LOGGER.log(Level.FINE, "Installer installed");
    this.installer = installer;
    SpiLoader.load(installer);
  }

  @Override
  public PyBuiltIn getBuiltIn()
  {
    return this.builtin;
  }

  public boolean isStarted()
  {
    return backend != null;
  }

  /**
   * Starts the subinterpreter with the legacy configuration (shared GIL,
   * shared obmalloc - the same fixed values this method always used).
   * Free-threaded Python refuses that configuration, so there it starts
   * with the isolated one of {@link SubInterpreterBuilder#ownGil()}, which
   * imports only extension modules that support it.
   *
   * <p>
   * {@link MainInterpreter#start} must already have loaded the native
   * libraries (this call reuses the process-wide Python/JPype native
   * libraries loaded by the main interpreter; it does not load them
   * again).</p>
   *
   * @see org.jpype.SubInterpreterBuilder for a configurable alternative
   * (own-GIL isolation, allow_fork/exec/threads, etc.).
   */
  public synchronized void start()
  {
    if (NativeLauncherControl.isFreeThreaded())
      start(false, false, false, true, false, true, true);
    else
      start(true, false, false, true, false, false, false);
  }

  /**
   * Starts the subinterpreter with an explicit {@code PyInterpreterConfig}.
   *
   * Package-private: external callers should go through
   * {@link SubInterpreterBuilder}, which validates the legal combinations
   * of these flags before calling here.
   */
  synchronized void start(boolean useMainObmalloc, boolean allowFork, boolean allowExec,
          boolean allowThreads, boolean allowDaemonThreads,
          boolean checkMultiInterpExtensions, boolean ownGil)
  {
    if (terminated)
      throw new IllegalStateException("interpreter is terminated");
    if (backend != null)
      return;

    // Starting one is a call into the main interpreter, refused once that
    // is closing: it cannot finalize while a subinterpreter remains.
    NativeContext mainContext = MainInterpreter.getInstance().nativeContext();
    if (mainContext != null)
      mainContext.enterCall();
    try
    {
      this.context = NativeLauncherControl.startSubInterpreter(this,
              useMainObmalloc, allowFork, allowExec, allowThreads,
              allowDaemonThreads, checkMultiInterpExtensions, ownGil);
      OPEN.add(this);
    } catch (RuntimeException | Error ex)
    {
      // The interpreter was ended; forget what its startup set, so this
      // one reads as never started.
      backend = null;
      context = null;
      builtin = null;
      installer = null;
      stop = null;
      throw ex;
    } finally
    {
      if (mainContext != null)
        mainContext.exitCall();
    }

    // Control is back on the Java thread here. Confirm the launch didn't
    // leave the subinterpreter's GIL held on the calling thread.
    if (NativeLauncherControl.isGilHeld())
    {
      LOGGER.severe("GIL still held on calling thread after subinterpreter launch - leaked GIL acquire during startup.");
    }
  }

  /**
   * Closes the subinterpreter.
   *
   * This is irrevokable.  New calls into the subinterpreter are refused with
   * {@link IllegalStateException}, and calls already running in it are
   * waited for before it ends.  Closing an interpreter that was never
   * started, or one that is already closed, does nothing.
   *
   * @throws IllegalStateException if called from code running in this
   * subinterpreter.
   */
  @Override
  public void close()
  {
    close(0);
  }

  void close(long waitMillis)
  {
    NativeContext ctx;
    synchronized (this)
    {
      if (terminated || this.context == null)
        return;
      ctx = this.context;
    }
    // Refuse before changing anything.
    ctx.checkNotInCall();
    try
    {
      if (waitMillis > 0)
      {
        if (!closeLock.tryLock(waitMillis, java.util.concurrent.TimeUnit.MILLISECONDS))
        {
          LOGGER.severe("The subinterpreter is still being closed; leaving it open.");
          return;
        }
      } else
        closeLock.lock();
    } catch (InterruptedException ex)
    {
      Thread.currentThread().interrupt();
      return;
    }
    try
    {
      synchronized (this)
      {
        if (terminated)
          return;
      }
      // Shutdown hooks registered from Python may still call Python.
      ctx.runShutdownHooks();
      if (!ctx.quiesce(waitMillis))
      {
        LOGGER.severe("Calls into the subinterpreter did not return in time; leaving it open.");
        return;
      }
      // Not under this object's lock: ending it waits for Python's own
      // threads, which must still be able to reach close() and be refused.
      if (!terminated)
        closeQuiesced();
    } finally
    {
      closeLock.unlock();
    }
  }

  private void closeQuiesced()
  {
    OPEN.remove(this);

    // The reference queue thread and the JVM shutdown hook both call into
    // the native context, which ending the interpreter frees.
    this.context.detach();
    // Python's own exit steps run first, with Java still usable; the native
    // class wrappers are released after them.
    NativeLauncherControl.finishSub(this.context.address());
    this.context.releaseAfterEnd();
    terminated = true;
    backend = null;
  }
}
