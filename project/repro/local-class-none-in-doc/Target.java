public class Target {
  public static Object make() {
    class Local {
      public Local self() { return this; }
    }
    return new Local();
  }
}
