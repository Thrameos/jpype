public class Target
{
  public static String f(long v)
  {
    return "long";
  }

  public static String f(Object v)
  {
    return "Object";
  }

  public static class Eq
  {
    public boolean equals(int v)
    {
      return true;
    }
  }

  public static String fromJava()
  {
    int i = 1;
    return f(i) + " " + new Eq().equals(i);
  }
}
