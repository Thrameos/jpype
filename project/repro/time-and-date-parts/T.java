public class T
{
  public static long millis(java.sql.Time t) { return Math.floorMod(t.getTime(), 1000L); }

  public static java.sql.Time half() { return new java.sql.Time(3723456L); }

  public static java.sql.Time make(int millis)
  {
    return new java.sql.Time(java.sql.Time.valueOf("01:02:03").getTime() + millis);
  }

  public static java.sql.Timestamp stamp()
  {
    java.sql.Timestamp t = java.sql.Timestamp.valueOf("2024-05-06 07:08:09");
    t.setNanos(456000000);
    return t;
  }

  public static int nanos(java.sql.Timestamp t) { return t.getNanos(); }

  public static String date(java.sql.Date d) { return "Date " + d + " ms=" + d.getTime(); }

  public static String utilDate(java.util.Date d) { return d.getClass().getName(); }

  public static String both(java.sql.Date d) { return "Date"; }

  public static String both(java.sql.Timestamp d) { return "Timestamp"; }
}
