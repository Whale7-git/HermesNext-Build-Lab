#!/usr/bin/env python3
"""Select or create an iPhone 14 Pro Max simulator with Simplified Chinese locale."""

import json
import os
import re
import subprocess
import sys


def run_json(cmd):
    return json.loads(subprocess.check_output(cmd, text=True))


def main():
    devices_data = run_json(["xcrun", "simctl", "list", "devices", "available", "-j"])
    runtimes_data = run_json(["xcrun", "simctl", "list", "runtimes", "-j"])

    # Pick newest standard iOS runtime
    ios_runtimes = []
    for rt in runtimes_data.get("runtimes", []):
        if not rt.get("isAvailable"):
            continue
        ident = rt.get("identifier", "")
        if re.fullmatch(r"com\.apple\.CoreSimulator\.SimRuntime\.iOS-\d+-\d+", ident):
            nums = [int(x) for x in re.findall(r"\d+", ident)[:2]]
            ios_runtimes.append((nums, ident))
    ios_runtimes.sort(reverse=True)
    if not ios_runtimes:
        sys.exit("No available standard iOS Simulator runtime found")

    target_udid = None
    target_name = None
    target_runtime = None

    # 1. Prefer existing iPhone 14 Pro Max on newest runtime
    for _, rt_id in ios_runtimes:
        for dev in devices_data.get("devices", {}).get(rt_id, []):
            if dev.get("isAvailable") and dev.get("name") == "iPhone 14 Pro Max":
                target_udid = dev["udid"]
                target_name = dev["name"]
                target_runtime = rt_id
                break
        if target_udid:
            break

    # 2. Otherwise create iPhone 14 Pro Max on newest runtime
    if not target_udid:
        newest_rt = ios_runtimes[0][1]
        devtypes = run_json(["xcrun", "simctl", "list", "devicetypes", "-j"]).get("devicetypes", [])
        dt_id = None
        for dt in devtypes:
            if dt.get("name") == "iPhone 14 Pro Max":
                dt_id = dt["identifier"]
                break
        if dt_id:
            try:
                target_udid = subprocess.check_output(
                    ["xcrun", "simctl", "create", "iPhone 14 Pro Max", dt_id, newest_rt],
                    text=True,
                    stderr=subprocess.STDOUT,
                ).strip()
                target_name = "iPhone 14 Pro Max"
                target_runtime = newest_rt
            except subprocess.CalledProcessError as exc:
                print(f"Note: simctl create iPhone 14 Pro Max failed ({exc.output.strip()}), falling back to available Pro Max")

    # 3. Fallback to any Pro Max if device type is unavailable on runner
    if not target_udid:
        for _, rt_id in ios_runtimes:
            for dev in devices_data.get("devices", {}).get(rt_id, []):
                name = dev.get("name", "")
                if dev.get("isAvailable") and "iPhone" in name and "Pro Max" in name:
                    target_udid = dev["udid"]
                    target_name = name
                    target_runtime = rt_id
                    break
            if target_udid:
                break

    if not target_udid:
        sys.exit("Unable to locate or create an iPhone 14 Pro Max simulator")

    # Boot & apply Simplified Chinese locale
    subprocess.run(["xcrun", "simctl", "boot", target_udid], check=False)
    subprocess.run(["xcrun", "simctl", "bootstatus", target_udid, "-b"], check=True)
    subprocess.run(
        ["xcrun", "simctl", "spawn", target_udid, "defaults", "write", "Apple Global Domain", "AppleLanguages", "-array", "zh-Hans"],
        check=False,
    )
    subprocess.run(
        ["xcrun", "simctl", "spawn", target_udid, "defaults", "write", "Apple Global Domain", "AppleLocale", "-string", "zh_CN"],
        check=False,
    )
    subprocess.run(
        ["xcrun", "simctl", "spawn", target_udid, "launchctl", "kickstart", "-k", "system/com.apple.SpringBoard"],
        check=False,
    )

    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a", encoding="utf-8") as f:
            f.write(f"udid={target_udid}\n")
            f.write(f"name={target_name}\n")
            f.write(f"runtime={target_runtime}\n")

    print(f"Selected Simulator: {target_name} ({target_udid}, {target_runtime})")


if __name__ == "__main__":
    main()
