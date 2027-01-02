public class Bad implements java.io.Serializable {
    public static boolean fail = true;
    private void writeObject(java.io.ObjectOutputStream o) throws java.io.IOException {
        o.defaultWriteObject(); o.writeInt(1); o.writeUTF("tail of Bad");
    }
    private void readObject(java.io.ObjectInputStream i) throws java.io.IOException, ClassNotFoundException {
        i.defaultReadObject();
        if (fail) throw new java.io.IOException("boom");
        i.readInt(); i.readUTF();
    }
}
