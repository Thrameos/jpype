public class Outer
{
  public static final class Companion
  {
    public String greet()
    {
      return "hello";
    }
  }

  public static final Companion Companion = new Companion();
}
