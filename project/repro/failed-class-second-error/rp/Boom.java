package rp;

public class Boom {
  public static void cause() {
    throw new IllegalStateException("outer", new java.io.IOException("root"));
  }

  public static void own() {
    throw new Own(5);
  }

  public static class Own extends RuntimeException {
    public Own(int code) {
      super("code " + code);
    }
  }
}
