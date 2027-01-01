public class Target
{
  public static class A
  {
    public String k(Number v)
    {
      return "k(Number)";
    }
  }

  public static class B extends A
  {
    public String k(Object v)
    {
      return "k(Object)";
    }
  }

  public static class OneClass
  {
    public String k(Number v)
    {
      return "k(Number)";
    }

    public String k(Object v)
    {
      return "k(Object)";
    }
  }

  public interface Text
  {
    default String q(String v)
    {
      return "q(String)";
    }
  }

  public static class C implements Text
  {
    public String q(Object v)
    {
      return "q(Object)";
    }
  }

  public interface Varargs
  {
    default String equals(Object... v)
    {
      return "varargs";
    }
  }

  public static class D implements Varargs
  {
  }

  public static String fromJava()
  {
    return new B().k(Integer.valueOf(1)) + " " + new C().q("a") + " " + new D().equals(null);
  }
}
