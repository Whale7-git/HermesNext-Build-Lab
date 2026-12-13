#!/usr/bin/env python3
"""Rename one shared API plus its actual callers, without changing behavior."""
from hashlib import sha256
from pathlib import Path
import json
import os
import re
import sys

descriptor = Path("Packages/HermesKit/Sources/HermesKit/Transcript/ToolDescriptor.swift")
before = "public static func describe(_ name: String) -> ToolDescriptor"
after = "public static func benchmarkDescribe(_ name: String) -> ToolDescriptor"
original = descriptor.read_text()
assert original.count(before) == 1 and after not in original
edits = {descriptor: original.replace(before, after, 1)}
consumer_count = 0
for root in ("App", "Packages", "Push", "UITests"):
    for p in sorted(Path(root).rglob("*.swift")):
        if p.is_symlink() or any(part.startswith(".") for part in p.parts):
            continue
        source = edits.get(p) or p.read_text()
        new, count = re.subn(r"\bToolDescriptor\.describe\b", "ToolDescriptor.benchmarkDescribe", source)
        if count:
            edits[p] = new
            if p.parts[0] == "App":
                consumer_count += count
assert consumer_count >= 2
assert any(p.parts[0] == "Packages" and p != descriptor for p in edits)
files = []
for p, value in sorted(edits.items()):
    p.write_text(value)
    files.append({"file": str(p), "sha256": sha256(p.read_bytes()).hexdigest()})
report = Path(sys.argv[1])
report.write_text(json.dumps({"app_call_sites": consumer_count, "edits": files}, sort_keys=True, indent=2) + "\n")
print(report.read_text())
