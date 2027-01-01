public class Target {
  public static class Named {}
  public static Object local() { class Local {} return new Local() {}; }
  public static Object named() { return new Named() {}; }
}
