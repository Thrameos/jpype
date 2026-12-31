#!/bin/bash
# Run orekit_jpype's test suite the way its own CI does, recording JUnit XML
# and exit codes.  Usage: run_orekit.sh <label> [jpype wheel]
# With a wheel, it replaces the JPype release orekit_jpype pins.
set -u
label=$1
wheel=${2:-}
out=$GITHUB_WORKSPACE/results/$label
mkdir -p "$out"
cd "$GITHUB_WORKSPACE/orekit"
rm -rf .venv
uv sync --extra tests --extra jdk4py
if [ -n "$wheel" ]; then
  uv pip install --reinstall --no-deps "$wheel"
fi
uv run --no-sync python -c "import jpype; print('JPype', jpype.__version__)" | tee "$out/version.txt"

run() {  # run <name> <command...>; record the exit code, never stop
  local name=$1; shift
  "$@" --junitxml="$out/$name.xml" -q -p no:cacheprovider
  echo "$name $?" >> "$out/codes.txt"
}

cd test
# First without the orekit-data package, as orekit_jpype's CI does.
run pyhelpers uv run --no-sync pytest PyhelpersTest.py
uv pip install git+https://gitlab.orekit.org/orekit/orekit-data.git
run main uv run --no-sync pytest
cd ../tests-jvm
# One process per file: each test starts its own JVM.
for f in *.py; do
  [ "$f" = conftest.py ] && continue
  run "jvm-${f%.py}" uv run --no-sync python -m pytest "$f"
done
exit 0
