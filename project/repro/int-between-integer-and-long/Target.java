public class Target {
  public static class Two {
    public static String f(Integer x) { return "Integer"; }
    public static String f(Long x) { return "Long"; }
  }
  public static String javaCalls() { return Two.f(1); }
}
