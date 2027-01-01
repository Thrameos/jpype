public class Target {
  public static class A {
    public String f(Object o) { return "f(Object)"; }
    public static String f(CharSequence s) { return "static f(CharSequence)"; }
  }
  public static String fromJava() { return new A().f("a"); }
}
