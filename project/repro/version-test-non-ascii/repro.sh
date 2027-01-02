#!/bin/sh
# usage: repro.sh /path/to/venv /path/to/built/jpype-tree   (JAVA_HOME set)
# Runs testUnsupportedClassVersionMessage with jpype installed in a non-ASCII folder, then an ASCII one.
V=$1; T=$2; W=$(mktemp -d)
SP=$(echo $V/lib/python3*/site-packages)
for d in a "$(printf '\303\251')"; do
    mkdir "$W/$d"; cp -r $T/jpype $T/org.jpype.jar $T/test $T/pyproject.toml "$W/$d"/
    cd "$W/$d" && echo "folder $d:" && PYTHONPATH="$W/$d:$SP" $V/bin/python -S -m pytest -q -p no:randomly \
        -p no:cacheprovider test/jpypetest/test_startup.py -k testUnsupportedClassVersionMessage 2>&1 | tail -1
done
rm -rf "$W"
