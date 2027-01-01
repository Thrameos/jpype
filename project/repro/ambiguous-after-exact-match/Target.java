public class Target {
  public static class A { public static String f(Integer a){return "Integer";} public static String f(Long a){return "Long";} public static String f(boolean a){return "boolean";} }
  public static class B { public static String f(Long a){return "Long";} public static String f(boolean a){return "boolean";} }
  public static String javaCalls() { return A.f(true) + " " + A.f(1); }
}
