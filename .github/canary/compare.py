"""Compare a downstream suite's results on released JPype and on this build.

Only what passes on the release and fails on this build is reported: failures
both share are the downstream project's own.  A run that crashed (no
JUnit file, or killed by a signal) on this build counts as failing all its
tests.

Usage: compare.py <project> <baseline dir> <canary dir>
Writes a Markdown summary to $GITHUB_STEP_SUMMARY and exits 1 on any
regression.
"""
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def outcomes(path):
    """Map test id to 'pass', 'fail' or 'skip' for one JUnit file."""
    result = {}
    for case in ET.parse(path).iter("testcase"):
        key = "%s::%s" % (case.get("classname"), case.get("name"))
        if case.find("failure") is not None or case.find("error") is not None:
            result[key] = "fail"
        elif case.find("skipped") is not None:
            result[key] = "skip"
        else:
            result[key] = "pass"
    return result


def load(root):
    root = Path(root)
    codes = {}
    codes_file = root / "codes.txt"
    if codes_file.exists():
        for line in codes_file.read_text().splitlines():
            name, code = line.rsplit(" ", 1)
            codes[name] = int(code)
    runs = {}
    for name in codes:
        xml = root / (name + ".xml")
        runs[name] = outcomes(xml) if xml.exists() else None
    version = (root / "version.txt").read_text().strip() if (root / "version.txt").exists() else "?"
    return version, codes, runs


def main(project, base_dir, canary_dir):
    base_version, base_codes, base_runs = load(base_dir)
    canary_version, canary_codes, canary_runs = load(canary_dir)
    lines = ["## %s canary" % project, "",
             "Baseline: %s; this build: %s" % (base_version, canary_version), ""]
    regressions = []
    for name, base in base_runs.items():
        canary = canary_runs.get(name)
        code = canary_codes.get(name)
        crashed = canary is None or (code is not None and code >= 128)
        if base is None:
            continue
        passed = [key for key, outcome in sorted(base.items()) if outcome == "pass"]
        if crashed:
            if passed:
                regressions.append("| %s | all %d passing tests | crashed (exit %s) |"
                                   % (name, len(passed), code))
            continue
        for key in passed:
            now = canary.get(key, "missing")
            if now not in ("pass", "skip"):
                regressions.append("| %s | `%s` | %s |" % (name, key, now))
    if regressions:
        lines += ["**Passing on the release, failing on this build:**", "",
                  "| Run | Test | On this build |", "|---|---|---|"] + regressions
    else:
        lines.append("No regressions: everything that passes on the release passes on this build.")
    shared = sum(1 for run in base_runs.values() if run
                 for outcome in run.values() if outcome == "fail")
    lines += ["", "Failing on both (not reported): %d" % shared]
    text = "\n".join(lines) + "\n"
    print(text)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as f:
            f.write(text)
    return 1 if regressions else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[3]))
