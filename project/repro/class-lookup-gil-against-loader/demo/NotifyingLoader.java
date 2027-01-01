package demo;

import java.lang.management.ManagementFactory;
import java.lang.management.ThreadInfo;
import java.lang.management.ThreadMXBean;
import java.net.URL;
import java.net.URLClassLoader;
import java.util.concurrent.CountDownLatch;

/**
 * An ordinary class loader that tells a listener when it loads demo.Other.
 * It is not registered as parallel capable, so ClassLoader.loadClass holds the
 * monitor of the loader for the whole load, the listener included.
 */
public class NotifyingLoader extends URLClassLoader
{
  public final CountDownLatch loading = new CountDownLatch(1);
  private final Runnable listener;
  private final boolean waitFirst;

  /** waitFirst: wait for a blocked thread before the listener is called. */
  public NotifyingLoader(URL[] urls, Runnable listener, boolean waitFirst)
  {
    super(urls, ClassLoader.getPlatformClassLoader());
    this.listener = listener;
    this.waitFirst = waitFirst;
  }

  @Override
  protected Class<?> findClass(String name) throws ClassNotFoundException
  {
    if (name.equals("demo.Other"))
    {
      loading.countDown();
      if (waitFirst)
        awaitBlocked();
      listener.run();
    }
    return super.findClass(name);
  }

  /** Wait until some thread is blocked on a monitor this thread owns. */
  public static boolean awaitBlocked()
  {
    ThreadMXBean mx = ManagementFactory.getThreadMXBean();
    long me = Thread.currentThread().getId();
    long end = System.nanoTime() + 5_000_000_000L;
    while (System.nanoTime() < end)
    {
      for (ThreadInfo ti : mx.getThreadInfo(mx.getAllThreadIds()))
        if (ti != null && ti.getLockOwnerId() == me)
        {
          System.out.println("blocked on the loader: " + ti.getThreadName());
          return true;
        }
      Thread.onSpinWait();
    }
    System.out.println("no thread blocked on the loader");
    return false;
  }

  /** Load demo.Other on a Java thread. */
  public Thread loadOther()
  {
    Thread t = new Thread(() ->
    {
      try
      {
        loadClass("demo.Other");
        System.out.println("demo.Other loaded");
      } catch (ClassNotFoundException ex)
      {
        ex.printStackTrace();
      }
    }, "loads-Other");
    t.setDaemon(true);
    t.start();
    return t;
  }

  public static Runnable javaListener()
  {
    return () -> System.out.println("listener (Java) called");
  }
}
