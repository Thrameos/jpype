public class Target
{
  public static String take(Throwable t)
  {
    if (t == null)
      return "null";
    Object o = t;
    return o.getClass().getName() + ", Throwable.class.isInstance=" + Throwable.class.isInstance(o);
  }
}
