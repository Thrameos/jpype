# Jars are lost when startJVM gets the class path as one string

A string is taken as one entry: `*` is expanded only if the string ends with it, and the whole
string is the glob pattern, so `[1]` in a folder name is read as a character set.

Run: `python repro.py` (`JAVA_HOME` set).
Expected: every jar named is found.
Seen, 3 of 3 runs, no error at start: `dir/*:x.jar` loses the folder; `x.jar:dir/*` and
`dir/*:dir/*` lose everything; `br[1]/*` finds nothing, as a string and in a list.
Control: the list form, `-Djava.class.path=`, and `addClassPath("br[1]/*")` find all jars.
Versions: JPype 1.8.2.dev0 and 1.7.1, CPython 3.12, JDK 25, Linux x86-64 (`:` separator).
