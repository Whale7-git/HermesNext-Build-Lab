#!/usr/bin/env python3
"""Aggregate shard-report.json and xcodebuild logs across all UI test shards into one summary."""

import json
import os
import pathlib
import re

WORKSPACE = pathlib.Path(os.environ["GITHUB_WORKSPACE"])
ARTIFACTS_DIR = WORKSPACE / "all-logs"
OUT_MD = WORKSPACE / "full-ui-test-summary.md"
STEP_SUMMARY = pathlib.Path(os.environ["GITHUB_STEP_SUMMARY"])

CASE_RE = re.compile(
    r"Test Case '-\[([^\s\]]+)\s+([^\]]+)\]' (passed|failed|skipped) \(([\d.]+) seconds\)\."
)


def parse_method_stats(suite_name: str) -> dict:
    """Parse per-method final outcomes from xcodebuild-<suite>.log if available."""
    short_suite = suite_name.split("/")[-1]
    candidates = list(ARTIFACTS_DIR.glob(f"**/xcodebuild-{short_suite}.log"))
    if not candidates:
        return {}
    # Keep the latest outcome per test method (handles retry iterations cleanly)
    outcomes: dict[str, str] = {}
    for log_path in candidates:
        try:
            text = log_path.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        for m in CASE_RE.finditer(text):
            method = m.group(2)
            status = m.group(3)
            outcomes[method] = status
    if not outcomes:
        return {}
    return {
        "passed": sum(1 for v in outcomes.values() if v == "passed"),
        "failed": sum(1 for v in outcomes.values() if v == "failed"),
        "skipped": sum(1 for v in outcomes.values() if v == "skipped"),
        "failed_methods": sorted(k for k, v in outcomes.items() if v == "failed"),
    }


def main():
    reports = []
    for p in sorted(ARTIFACTS_DIR.glob("**/shard-report.json")):
        try:
            reports.extend(json.loads(p.read_text(encoding="utf-8")))
        except Exception as exc:
            print(f"Warning: failed to read {p}: {exc}")

    passed = [r for r in reports if r["status"] == "PASSED"]
    failed = [r for r in reports if r["status"].startswith("FAILED")]
    timed_out = [r for r in reports if "TIMEOUT" in r["status"]]
    skipped = [r for r in reports if r["status"].startswith("SKIPPED")]
    total_crashes = sum(len(r.get("crashes") or []) for r in reports)

    target_ref = os.environ.get("TARGET_REF", "main")
    upstream_commit = os.environ.get("UPSTREAM_COMMIT", "")
    test_suite = os.environ.get("TEST_SUITE", "all")
    only_testing = os.environ.get("ONLY_TESTING", "").strip()
    commit_display = f"`{upstream_commit[:12]}`" if upstream_commit else "unknown"
    scope_display = f"`{test_suite}`" + (f" (`{only_testing}`)" if only_testing else "")

    lines = [
        "# HermesNext iPhone 14 Pro Max UI 测试汇总",
        "",
        f"- **被测版本**: `Whale7-git/HermesNext@{target_ref}` ({commit_display}) | **测试范围**: {scope_display}",
        f"- **测试集统计**: 总计 {len(reports)} | 通过 {len(passed)} | 失败 {len(failed)} | 超时降级 {len(timed_out)} | 预算跳过 {len(skipped)} | 崩溃报告 {total_crashes}",
        "",
        "## 分集结果总表",
        "",
        "| 分片 | 测试集 | 状态 | 用例明细 (通过/失败/跳过) | 耗时 (s) | 崩溃报告 |",
        "| :--- | :--- | :--- | :--- | ---: | :--- |",
    ]

    method_cache: dict[str, dict] = {}
    for r in reports:
        crashes = ", ".join(r.get("crashes") or []) or "-"
        stats = parse_method_stats(r["suite"])
        method_cache[r["suite"]] = stats
        if stats:
            detail = f"{stats['passed']} / {stats['failed']} / {stats['skipped']}"
        else:
            detail = "-"
        lines.append(
            f"| `{r['shard']}` | `{r['suite']}` | **{r['status']}** | {detail} | {r['elapsed_sec']} | {crashes} |"
        )

    if failed or timed_out:
        lines.extend(["", "## 失败与超时明细", ""])
        for r in failed + timed_out:
            lines.append(f"### `{r['suite']}` ({r['status']})")
            stats = method_cache.get(r["suite"]) or {}
            if stats.get("failed_methods"):
                lines.append(f"- 失败方法: {', '.join(f'`{m}`' for m in stats['failed_methods'])}")
            for fl in r.get("failed_lines") or []:
                lines.append(f"- `{fl}`")
            for mr in r.get("method_results") or []:
                lines.append(f"- 方法隔离 `{mr['method']}`: **{mr['status']}** ({mr['elapsed_sec']}s)")
            lines.append("")

    lines.extend([
        "## 云端无头模拟器物理边界说明",
        "",
        "- 真实麦克风声学录入、APNs 真机推送、系统定时暗色切换及 iPad/Duo 物理双屏未包含在真机硬件路径中。",
        "",
    ])

    md = "\n".join(lines)
    OUT_MD.write_text(md, encoding="utf-8")
    with open(STEP_SUMMARY, "a", encoding="utf-8") as sf:
        sf.write(md)


if __name__ == "__main__":
    main()
