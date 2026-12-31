public class Overloads
{
  public static String widen(long x) { return "fixed(long)"; }
  public static String widen(int... x) { return "varargs(int...)"; }

  public static String floating(double x) { return "fixed(double)"; }
  public static String floating(int... x) { return "varargs(int...)"; }

  public static String pair(Object a, Object b) { return "fixed(Object,Object)"; }
  public static String pair(String... x) { return "varargs(String...)"; }

  public static String head(Object a) { return "fixed(Object)"; }
  public static String head(String a, String... x) { return "varargs(String,String...)"; }

  // What javac and the JVM choose for the same static argument types.
  public static String java(String name)
  {
    int i = 5;
    long l = 5L;
    String s = "a";
    switch (name)
    {
      case "widen(int)": return widen(i);
      case "floating(int)": return floating(i);
      case "pair(String,String)": return pair(s, s);
      case "head(String)": return head(s);
      case "control widen(long)": return widen(l);
      case "control widen(int,int)": return widen(i, i);
      case "control pair(String,String,String)": return pair(s, s, s);
      default: throw new IllegalArgumentException(name);
    }
  }
}
