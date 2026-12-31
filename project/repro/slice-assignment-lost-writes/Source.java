import java.lang.invoke.MethodHandles;
import java.lang.invoke.VarHandle;

public class Source
{
  static final VarHandle V = MethodHandles.arrayElementVarHandle(int[].class);
  static volatile boolean stop;
  public static volatile int lost;
  public static volatile int writes;
  static Thread thread;

  public static int read(int[] a, int i) { return (int) V.getVolatile(a, i); }

  public static void writeInThread(int[] a, int i, int v) throws InterruptedException
  {
    Thread t = new Thread(() -> V.setVolatile(a, i, v));
    t.start();
    t.join();
  }

  /** One thread owns a[i]: it writes, waits a moment and reads it back. */
  public static void start(int[] a, int i)
  {
    stop = false;
    lost = 0;
    writes = 0;
    thread = new Thread(() ->
    {
      int v = 0;
      while (!stop)
      {
        V.setVolatile(a, i, ++v);
        for (int k = 0; k < 200; k++)
          Thread.onSpinWait();
        if ((int) V.getVolatile(a, i) != v)
          lost++;
        writes++;
      }
    });
    thread.start();
  }

  public static int finish() throws InterruptedException
  {
    stop = true;
    thread.join();
    return lost;
  }
}
