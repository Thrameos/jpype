public class Source
{
  public interface Run { void run(); }

  public static void fail() { throw new Bad(); }

  public static String call(Run r)
  {
    try
    {
      r.run();
    } catch (Throwable t)
    {
      return t.getClass().getName() + ": " + t.getMessage();
    }
    return "nothing";
  }
}
