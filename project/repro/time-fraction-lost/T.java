public class T {
  public static long millis(java.sql.Time t) { return Math.floorMod(t.getTime(), 1000L); }
  public static java.sql.Time half() { return new java.sql.Time(3723456L); }
  public static int nanos(java.sql.Timestamp t) { return t.getNanos(); }
}
