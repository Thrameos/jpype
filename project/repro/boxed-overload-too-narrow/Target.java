public class Target {
  public static class Num { public static String f(Number a){return "Number";} public static String f(Long a){return "Long";} }
  public static class Obj { public static String f(Object a){return "Object";} public static String f(Long a){return "Long";} }
  public static class Flt { public static String f(Object a){return "Object";} public static String f(Float a){return "Float";} }
  public static String javaCalls() { return Num.f(1) + " " + Obj.f(1) + " " + Flt.f(1.5); }
}
