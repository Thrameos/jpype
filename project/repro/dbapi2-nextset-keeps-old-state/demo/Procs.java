package demo;

import java.sql.*;

public class Procs {
  public static void two(ResultSet[] a, ResultSet[] b) throws SQLException {
    Connection c = DriverManager.getConnection("jdbc:default:connection");
    a[0] = c.createStatement().executeQuery("select a from t");
    b[0] = c.createStatement().executeQuery("select b from t");
  }
}
