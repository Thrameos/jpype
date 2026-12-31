public class Source
{
  public static class Named extends RuntimeException
  {
    public Named() { super("boom"); }
  }

  public static void throw_named() { throw new Named(); }

  public static void throw_anonymous() { throw new RuntimeException("boom") {}; }

  public static Object return_named() { return new Named(); }

  public static Object return_anonymous() { return new RuntimeException("boom") {}; }
}
