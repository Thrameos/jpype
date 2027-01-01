package demo;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.ResultSet;
import java.sql.SQLException;

public class Procs
{
  /** A Derby procedure that returns two result sets. */
  public static void two(ResultSet[] first, ResultSet[] second) throws SQLException
  {
    Connection cx = DriverManager.getConnection("jdbc:default:connection");
    first[0] = cx.createStatement().executeQuery("select a from t");
    second[0] = cx.createStatement().executeQuery("select b from t");
  }
}
