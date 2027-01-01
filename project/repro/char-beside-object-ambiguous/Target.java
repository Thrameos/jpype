public class Target {
  public static String f(char c) { return "char"; }
  public static String f(Object o) { return "Object"; }
  public static String javaCalls() { return f(65); }
}
