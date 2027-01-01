public class Target
{
  public static String type(Number v)
  {
    return v.getClass().getName();
  }

  public static String objectType(Object v)
  {
    return v.getClass().getName();
  }
}
