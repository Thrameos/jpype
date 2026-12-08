#!/bin/sh
# Build each reproduction for one interpreter and run it.
#   ./run_probes.sh python3.12 out-cpython
#   ./run_probes.sh pypy3.11 out-pypy
# Crashes in metatype-mro are expected on PyPy; the exit status is printed.
set -u
PY=$1
OUT=$(mkdir -p "$2" && cd "$2" && pwd)
HERE=$(cd "$(dirname "$0")" && pwd)
INC=$($PY -c "import sysconfig; print(sysconfig.get_paths()['include'])")
SUF=$($PY -c "import sysconfig; print(sysconfig.get_config_var('EXT_SUFFIX'))")

build() {  # source, directory
    mod=$(sed -n 's/.*PyInit_\([a-z0-9_]*\).*/\1/p' "$1")
    mkdir -p "$2"
    gcc -shared -fPIC -I"$INC" "$1" -o "$2/$mod$SUF" || exit 1
}
run() {  # directory, script, arguments
    dir=$1; script=$2; shift 2
    printf '== %s %s\n' "$(basename "$script")" "$*"
    PYTHONPATH="$dir" $PY "$script" "$@" > "$OUT/last.txt" 2>&1
    status=$?
    tail -5 "$OUT/last.txt"
    printf '   exit %s\n' "$status"
}

for c in "$HERE"/c-api-probes/*.c; do
    build "$c" "$OUT/c-api-probes"
done
for r in "$HERE"/c-api-probes/run_*.py; do
    run "$OUT/c-api-probes" "$r"
done

# The three metatype variants all define module "meta"; each gets its own
# directory.
for v in meta meta_mro meta_getattro; do
    build "$HERE/metatype-mro/$v.c" "$OUT/$v"
    for a in call hand; do
        run "$OUT/$v" "$HERE/metatype-mro/run.py" "$a"
    done
    for a in cmro pymro; do
        run "$OUT/$v" "$HERE/metatype-mro/run2.py" "$a"
    done
done

for p in "$HERE"/pure-python/*.py; do
    run "$OUT" "$p"
done
