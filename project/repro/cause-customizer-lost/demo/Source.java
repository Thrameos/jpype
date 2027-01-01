package demo;

public class Source
{
  public static void direct()
  {
    throw new RuntimeException("top", new Cause());
  }

  public static void deep()
  {
    throw new RuntimeException("top", new IllegalStateException("middle", new Deep()));
  }
}
