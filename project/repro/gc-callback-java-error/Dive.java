public class Dive
{
  static void deep(Runnable r)
  {
    try
    {
      deep(r);
    } catch (StackOverflowError e)
    {
      r.run();
    }
  }

  public static void go(Runnable r, long stack) throws InterruptedException
  {
    Thread t = new Thread(null, () ->
    {
      try
      {
        deep(r);
      } catch (Throwable e)
      {
      }
    }, "dive", stack);
    t.start();
    t.join();
  }
}
