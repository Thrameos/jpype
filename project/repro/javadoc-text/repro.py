import glob
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = {}
PARTS = []


def case(fn):
    CASES[fn.__name__] = fn
    return fn


def jdk(tool):
    return os.path.join(os.environ["JAVA_HOME"], "bin", tool)


def javac(out, files=None):
    files = files or glob.glob(os.path.join(HERE, "**", "*.java"), recursive=True)
    subprocess.run([jdk("javac"), "-d", out] + files, check=True)


def child(tmp, name, *args, timeout=60):
    """Run one case in its own process and return what it printed as JSON."""
    cmd = [sys.executable, os.path.abspath(__file__), "--child", tmp, name]
    try:
        p = subprocess.run(cmd + list(args), cwd=tmp, timeout=timeout, text=True,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except subprocess.TimeoutExpired:
        return {"died": "HANG"}
    for line in p.stdout.splitlines():
        if line.startswith("RESULT "):
            return json.loads(line[7:])
    return {"died": "exit %s %s" % (p.returncode, p.stderr.strip()[-300:])}


def attempt(fn):
    """'ok <value>' or 'error <type>: <first line of the message>'."""
    try:
        value = fn()
    except BaseException as ex:
        text = str(ex).strip().split("\n")[0]
        return "error %s: %s" % (type(ex).__name__, text[:120])
    return "ok %s" % (str(value)[:200],)


def part(name, reproduced, control_ok, seen):
    if not control_ok:
        word = "NOT SHOWN (the control failed)"
    else:
        word = "REPRODUCED" if reproduced else "NOT REPRODUCED"
    PARTS.append(control_ok and reproduced)
    print("%-28s %s | %s" % (name, word, seen))


def run(main):
    if sys.argv[1:2] == ["--child"]:
        result = CASES[sys.argv[3]](sys.argv[2], *sys.argv[4:])
        print("\nRESULT " + json.dumps(result))
        return
    with tempfile.TemporaryDirectory() as tmp:
        main(tmp)
    sys.exit(1 if any(PARTS) else 0)


DOC_CLASSES = ["jd.Code", "jd.Kbd", "jd.Full", "jd.Empty", "jd.Outer", "jd.Outer$Inner",
               "jd.WebLink", "jd.PlainLink", "jd.MailLink", "jd.Breaks"]

# name: (text under test, the nearest well formed or accepted text, what must appear)
HTML = {
    "attribute without value last": ('<x><a href="u" disabled>t</a></x>',
                                     '<x><a disabled href="u">t</a></x>', ["disabled=", "href='u'"]),
    'alt=""': ('<x><img alt="" src="s"></x>', '<x><img alt="a" src="s"></x>', ["alt=", "src='s'"]),
    "list after open <p>": ('<div><p>text<ul><li>a</li></ul></div>',
                            '<div><p>text</p><ul><li>a</li></ul></div>', ["</p><ul>"]),
    "several <br/>": ('<x>one<br/>two<br/>three<br/>four<br/>end</x>',
                      '<x>one<br>two<br>three<br>four<br>end</x>',
                      ["one", "two", "three", "four", "end"]),
    "unquoted attribute with ;": ('<x><a href=a;b>t</a></x>', '<x><a href="a;b">t</a></x>',
                                  ["href='a;b'"]),
    "unquoted attribute with //": ('<x><a href=a//b>t</a></x>', '<x><a href="a//b">t</a></x>',
                                   ["href='a//b'"]),
    "empty CDATA": ('<x>a<![CDATA[]]>b</x>', '<x>a<![CDATA[z]]>b</x>', ["a", "b"]),
    "<!--- n -->": ('<x>a<!--- n -->b</x>', '<x>a<!-- n -->b</x>', ["a", "b"]),
}


def dump(node):
    out = []
    child_ = node.getFirstChild()
    while child_ is not None:
        kind = child_.getNodeType()
        if kind == 1:
            attrs = child_.getAttributes()
            a = "".join(" %s='%s'" % (attrs.item(i).getNodeName(), attrs.item(i).getNodeValue())
                        for i in range(attrs.getLength()))
            out.append("<%s%s>%s</%s>" % (child_.getNodeName(), a, dump(child_), child_.getNodeName()))
        elif kind in (3, 4):
            out.append(str(child_.getNodeValue()))
        child_ = child_.getNextSibling()
    return "".join(out)


def start(tmp):
    import jpype
    jpype.startJVM(classpath=[os.path.join(tmp, "classes"), os.path.join(tmp, "api")])
    return jpype


@case
def doc(tmp, name):
    jpype = start(tmp)
    return {"doc": str(jpype.JClass(name).__doc__)}


@case
def method(tmp, name):
    jpype = start(tmp)
    return {"doc": str(getattr(jpype.JClass("jd.Params"), name).__doc__)}


@case
def order(tmp, first):
    jpype = start(tmp)
    if first == "parent":
        jpype.JClass("jd.Parent").__doc__
    return {"doc": str(jpype.JClass("jd.Child").__doc__)}


@case
def html(tmp):
    jpype = start(tmp)
    Html = jpype.JClass("org.jpype.html.Html")
    return {k: [attempt(lambda: dump(Html.newParser().parse(jpype.JString(t)))) for t in v[:2]]
            for k, v in HTML.items()}


def line(text):
    return " ".join(text.split())[:110]


def main(tmp):
    src = glob.glob(os.path.join(HERE, "jd", "*.java"))
    javac(os.path.join(tmp, "classes"), src)
    subprocess.run([jdk("javadoc"), "-quiet", "-Xdoclint:none", "-d", os.path.join(tmp, "api")] + src,
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    d = {n: child(tmp, "doc", n).get("doc", "died") for n in DOC_CLASSES}

    def has(n, *words):
        return not d[n].startswith("Java class '") and all(w in d[n] for w in words)

    def show(title, n, control, *words):
        part(title, not has(n, *words), control, line(d[n]))
    show("<kbd>", "jd.Kbd", has("jd.Code", "enter"), "enter", "to go on")
    show("empty <pre><code>", "jd.Empty", has("jd.Full", "int x"), "Example")
    show("nested class", "jd.Outer$Inner", has("jd.Outer", "outer class"), "inner class")
    show("plain word link", "jd.PlainLink", has("jd.WebLink", "the manual"), "the helper")
    show("mail link", "jd.MailLink", has("jd.WebLink", "the manual"), "the mailing list")
    show("javadoc with <br/>", "jd.Breaks", has("jd.Code", "enter"), "first", "second", "fifth")
    b = child(tmp, "method", "both").get("doc", "died")
    s = child(tmp, "method", "second").get("doc", "died")
    part("@param b alone", "b (int)" in s, "a (int)" in b and "b (`String" in b,
         line(s[s.find("Parameters"):]))
    p = child(tmp, "order", "parent").get("doc", "died")
    c = child(tmp, "order", "child").get("doc", "died")
    part("parent's __doc__ read first", "Text of the child" not in p, "Text of the child" in c,
         line(p))
    got = child(tmp, "html")
    if "died" in got:
        print(got)
        return
    for k, (tested, control) in got.items():
        def fine(r):
            if k == "list after open <p>":
                return r.startswith("ok") and "</p><ul>" in r
            return r.startswith("ok") and all(w in r for w in HTML[k][2])
        part(k, not fine(tested), fine(control), line(tested))


if __name__ == "__main__":
    run(main)
