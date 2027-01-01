public class Target {
  public static String f(Number a){return "Number";}
  public static String f(Object a){return "Object";}
  public static String javaCall() { return f(true); }
}
