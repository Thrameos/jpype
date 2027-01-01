public class Target {
  public static class Three {
    public static String f(Integer x) { return "Integer"; }
    public static String f(Long x) { return "Long"; }
    public static String f(boolean x) { return "boolean"; }
  }
  public static class Two {
    public static String f(Integer x) { return "Integer"; }
    public static String f(boolean x) { return "boolean"; }
  }
  public static String javaCalls() { return Three.f(true) + " " + Two.f(true); }
}
