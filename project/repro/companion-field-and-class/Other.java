public class Other
{
  public static final class Companion
  {
    public String greet()
    {
      return "hello";
    }
  }

  public static final Companion INSTANCE = new Companion();
}
