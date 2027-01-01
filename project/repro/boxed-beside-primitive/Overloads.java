public class Overloads
{
  public static String intOrLong(Integer x) { return "Integer"; }
  public static String intOrLong(long x) { return "long"; }

  public static String longOrDouble(Long x) { return "Long"; }
  public static String longOrDouble(double x) { return "double"; }

  // Control: the box and its own primitive type
  public static String same(Long x) { return "Long"; }
  public static String same(long x) { return "long"; }

  public static String java()
  {
    return intOrLong(1) + " " + longOrDouble(1) + " " + same(1);
  }
}
