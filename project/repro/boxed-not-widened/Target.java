public class Target
{
  public static String f(double v)
  {
    return "double";
  }

  public static String f(Object... v)
  {
    return "Object...";
  }

  public static String fromJava()
  {
    Integer i = 4;
    return f(i) + " " + Math.sqrt(i);
  }
}
