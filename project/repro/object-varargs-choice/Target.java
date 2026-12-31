public class Target
{
  public static String foo(Object o)
  {
    return "Object";
  }

  public static String foo(Object... o)
  {
    return "Object...";
  }

  public static String fromJava()
  {
    return foo(new String[]{"a", "b"});
  }

  public static int listSize()
  {
    return java.util.List.of(new String[]{"a", "b"}).size();
  }
}
