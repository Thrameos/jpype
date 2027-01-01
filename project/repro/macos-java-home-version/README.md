# macOS 10.10 to 10.15 are read as 10.1, so `java_home` is not asked

Wrong: `_jvmfinder` parses `platform.mac_ver()[0][:4]`, so `10.15.7` becomes `10.1`, below the `10.6` it asks for.
Run: `python repro.py` on any system; it runs the finder with a pretended macOS version.
Expected: `/usr/libexec/java_home` is run.
Seen: 3 of 3 runs.  What a Mac user sees was not run.
Control: version 11.2.
Versions: JPype master (cbcc5e94) and 1.7.1 by the same lines, CPython 3.12.
