public class Target {
  public static class X {
    public String s() { return "s()"; }
    public static String s(X x) { return "static s(X)"; }
  }
  public static class Y {   // the same, declared in the other order
    public static String s(Y y) { return "static s(Y)"; }
    public String s() { return "s()"; }
  }
  public static class One {
    public String self() { return "self()"; }
    public static String self(Object... a) { return "static self(Object...)"; }
  }
  public static class Sub extends One {}
  public static String javaCalls() {
    return X.s(new X()) + " " + Y.s(new Y()) + " " + new One().self() + " " + new Sub().self();
  }
}
