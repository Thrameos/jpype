public class Target {
  public static class A { public String k(Number x) { return "k(Number)"; } }
  public static class B extends A { public String k(Object x) { return "k(Object)"; } }
  public static class One {
    public String k(Number x) { return "k(Number)"; }
    public String k(Object x) { return "k(Object)"; }
  }
  public interface I { default String q(String x) { return "q(String)"; } }
  public static class Q implements I { public String q(Object x) { return "q(Object)"; } }
  public interface E { boolean equals(Object... x); }
  public static class V implements E { public boolean equals(Object... x) { return true; } }
  public static class S {
    public String f(Object x) { return "f(Object)"; }
    public static String f(CharSequence x) { return "static f(CharSequence)"; }
  }
  public static String javaCalls() {
    return new B().k(Integer.valueOf(1)) + " " + new One().k(Integer.valueOf(1)) + " " + new Q().q("s")
        + " " + new V().equals((Object) null) + " " + new S().f("s");
  }
}
