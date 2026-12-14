#!/usr/bin/env python3
"""Aggregate shard-report.json files across all UI test shards into one summary."""

import json
import os
import pathlib

WORKSPACE = pathlib.Path(os.environ["GITHUB_WORKSPACE"])
ARTIFACTS_DIR = WORKSPACE / "all-logs"
OUT_MD = WORKSPACE / "full-ui-test-summary.md"
STEP_SUMMARY = pathlib.Path(os.environ["GITHUB_STEP_SUMMARY"])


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

    lines = [
        "# HermesNext iPhone 14 Pro Max 全量 UI 测试汇总",
        "",
        f"- **总测试集**: {len(reports)} | **通过**: {len(passed)} | **失败**: {len(failed)} | **超时降级**: {len(timed_out)} | **预算跳过**: {len(skipped)}",
        "",
        "## 分集结果总表",
        "",
        "| 分片 | 测试集 | 状态 | 耗时 (s) | 崩溃报告 |",
        "| :--- | :--- | :--- | ---: | :--- |",
    ]

    for r in reports:
        crashes = ", ".join(r.get("crashes") or []) or "-"
        lines.append(f"| `{r['shard']}` | `{r['suite']}` | **{r['status']}** | {r['elapsed_sec']} | {crashes} |")

    if failed or timed_out:
        lines.extend(["", "## 失败与超时明细", ""])
        for r in failed + timed_out:
            lines.append(f"### `{r['suite']}` ({r['status']})")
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
