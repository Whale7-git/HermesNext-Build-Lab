#!/usr/bin/env python3
"""Non-blocking iOS Simulator UI test runner for HermesNext (iPhone 14 Pro Max).

Features:
- Uses pre-built .xctestrun from build-once job (test-without-building).
- Resets simulator app state (terminate + uninstall) before each suite to prevent
  cross-suite UserDefaults/SwiftData/QuickAction/tab pollution.
- Enforces per-suite hard timeout + stdout silence watchdog.
- Automatically degrades a timed-out suite to individual test-method execution
  so one hung test never blocks the remaining tests in the same file.
- Captures simulator screenshots, crash logs, and mock-backend tails on failures/timeouts.
- Emits machine-readable shard-report.json for cross-shard aggregation.
"""

import atexit
import json
import os
import pathlib
import re
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time

WORKSPACE = pathlib.Path(os.environ["GITHUB_WORKSPACE"])
UPSTREAM = WORKSPACE / "upstream"
LOG_DIR = WORKSPACE / "logs"
RES_DIR = WORKSPACE / "xcresult"
SHOT_DIR = LOG_DIR / "screenshots"
LOG_DIR.mkdir(parents=True, exist_ok=True)
RES_DIR.mkdir(parents=True, exist_ok=True)
SHOT_DIR.mkdir(parents=True, exist_ok=True)

SIM_UDID = os.environ["SIM_UDID"]
SHARD_NAME = os.environ["SHARD_NAME"]
TEST_SUITE = os.environ["TEST_SUITE"]
ONLY_TESTING = os.environ.get("ONLY_TESTING", "")
SHARD_TESTS = os.environ.get("SHARD_TESTS", "")
RERUN7_TESTS = os.environ.get("RERUN7_TESTS", "")
RERUN_FLAGS_TESTS = os.environ.get("RERUN_FLAGS_TESTS", "")
XCTESTRUN_PATH = os.environ["XCTESTRUN_PATH"]
STEP_SUMMARY = pathlib.Path(os.environ["GITHUB_STEP_SUMMARY"])

SCRIPT_MAX_SECONDS = 120 * 60
SUITE_TIMEOUT_DEFAULT = 1200     # 20 min per normal suite
SUITE_TIMEOUT_LARGE = 1800       # 30 min for large suites before degrading
SILENCE_TIMEOUT_SEC = 240        # 4 min without xcodebuild output => hung
METHOD_TIMEOUT_SEC = 240         # 4 min per isolated normal test method
SCRIPT_DEADLINE = time.monotonic() + SCRIPT_MAX_SECONDS

LARGE_SUITES = {
    "RequestCardUITests",
    "WidgetsUITests",
    "WidgetGalleryUITests",
    "VoiceUITests",
    "VoiceOverFocusUITests",
    "NewChatComposerUITests",
    "IndicatorsUITests",
    "PluginsUITests",
    "NativeNavigationUITests",
    "GatewaySwitcherUITests",
}

SUITE_BACKEND_ARGS = {
    "BotChatCompactUITests": ["--session-relay"],
    "GatewayRelayUITests": ["--session-relay"],
    "ChatRestProblemsUITests": ["--prompt-shape", "events"],
    "GroupChatUITests": ["--group-counts"],
    "IndicatorsUITests": ["--hermes-version", "0.23.4", "--session-authority"],
    "RowCountUITests": ["--group-counts", "--quiet-world"],
    "VoiceOverFocusUITests": ["--long-chat"],
}

IMPORTANT_RE = re.compile(
    r"(Test Suite '|Test Case '.*' (started|passed|failed|skipped)|Executed [0-9]+ test|: error: |\*\* (BUILD|TEST) |Timed out|Restarting after unexpected exit)"
)

TEST_METHOD_RE = re.compile(r"\bfunc\s+(test[A-Za-z0-9_]+)\s*\(\s*\)")

mock_proc = None
mock_log_file = None
mock_log_path = LOG_DIR / "mock-backend.log"
current_backend_args = None


def stop_mock_backend():
    global mock_proc, mock_log_file
    if mock_proc is not None and mock_proc.poll() is None:
        try:
            os.killpg(mock_proc.pid, signal.SIGTERM)
            mock_proc.wait(timeout=5)
        except Exception:
            try:
                os.killpg(mock_proc.pid, signal.SIGKILL)
            except Exception:
                pass
    mock_proc = None
    if mock_log_file is not None:
        try:
            mock_log_file.close()
        except Exception:
            pass
        mock_log_file = None


atexit.register(stop_mock_backend)


def ports_alive():
    for port in (19119, 18642):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                pass
        except OSError:
            return False
    return True


def start_mock_backend(extra_args=None, reason="initial"):
    global mock_proc, mock_log_file, current_backend_args
    extra = list(extra_args or [])
    stop_mock_backend()
    argv_list = ["Tools/mock-hermes/backend.py", "--port", "19119", "--gateway-port", "18642"] + extra
    mock_log_file = open(mock_log_path, "a", encoding="utf-8", errors="replace")
    mock_log_file.write(f"\n===== MOCK BACKEND START ({reason}, args={extra}) @ {time.strftime('%H:%M:%S')} =====\n")
    mock_log_file.flush()
    bootstrap = (
        'import runpy, socket, sys; '
        'socket.getfqdn = lambda name="": "localhost"; '
        f'sys.argv = {argv_list!r}; '
        'runpy.run_path("Tools/mock-hermes/backend.py", run_name="__main__")'
    )
    mock_proc = subprocess.Popen(
        [sys.executable, "-u", "-c", bootstrap],
        cwd=str(UPSTREAM),
        stdout=mock_log_file,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    for _ in range(180):
        if ports_alive():
            current_backend_args = extra
            print(f"Mock backend ready ({reason}, extra_args={extra}).", flush=True)
            return
        if mock_proc.poll() is not None:
            print("=== mock-backend.log (early exit) ===", flush=True)
            print(mock_log_path.read_text(errors="replace")[-3000:], flush=True)
            sys.exit("Mock backend exited before ports were ready")
        time.sleep(0.5)
    sys.exit("Mock service failed to listen on ports 19119/18642")


def ensure_mock_backend(suite_label, force_restart=False):
    global mock_log_file
    needed_args = SUITE_BACKEND_ARGS.get(suite_label, [])
    if force_restart or mock_proc is None or mock_proc.poll() is not None or not ports_alive() or current_backend_args != needed_args:
        start_mock_backend(extra_args=needed_args, reason=f"suite-{suite_label}")
    elif mock_log_file is not None:
        mock_log_file.write(f"\n----- SUITE: {suite_label} @ {time.strftime('%H:%M:%S')} -----\n")
        mock_log_file.flush()


def tail_file(path, n=30):
    if not path.exists():
        return ""
    return "\n".join(path.read_text(errors="replace").splitlines()[-n:])


def capture_screenshot(tag):
    out = SHOT_DIR / f"{SHARD_NAME}-{tag}.png"
    subprocess.run(["xcrun", "simctl", "io", SIM_UDID, "screenshot", str(out)], check=False)


def reset_app_state():
    """Terminate and uninstall the app between suites so persisted state never leaks."""
    for bundle_id in ("com.whale7.hermesnext.dev", "com.whale7.hermesnext"):
        subprocess.run(
            ["xcrun", "simctl", "terminate", SIM_UDID, bundle_id],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        subprocess.run(
            ["xcrun", "simctl", "uninstall", SIM_UDID, bundle_id],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


def terminate_app_and_recover(reboot=False):
    for bundle_id in ("com.whale7.hermesnext.dev", "com.whale7.hermesnext"):
        subprocess.run(["xcrun", "simctl", "terminate", SIM_UDID, bundle_id], check=False)
    if reboot:
        print(f"Rebooting simulator {SIM_UDID} after timeout...", flush=True)
        subprocess.run(["xcrun", "simctl", "shutdown", SIM_UDID], check=False)
        time.sleep(2)
        subprocess.run(["xcrun", "simctl", "boot", SIM_UDID], check=False)
        subprocess.run(["xcrun", "simctl", "bootstatus", SIM_UDID, "-b"], check=False, timeout=180)


def check_crash_reports(since_ts):
    diag_dir = pathlib.Path.home() / "Library/Logs/DiagnosticReports"
    if not diag_dir.exists():
        return []
    crash_dir = LOG_DIR / "crashes"
    crash_dir.mkdir(parents=True, exist_ok=True)
    found = []
    for p in sorted(diag_dir.glob("*Hermes*.ips")):
        try:
            if p.stat().st_mtime >= since_ts:
                shutil.copy2(p, crash_dir / p.name)
                found.append(p.name)
        except OSError:
            pass
    return found


def discover_test_methods(suite_short):
    methods = []
    for swift_file in UPSTREAM.glob(f"UITests/**/{suite_short}.swift"):
        text = swift_file.read_text(encoding="utf-8", errors="replace")
        for m in TEST_METHOD_RE.finditer(text):
            name = m.group(1)
            if name not in methods:
                methods.append(name)
    return methods


def run_streamed_with_watchdog(cmd, log_path, hard_timeout_sec, silence_timeout_sec):
    proc = subprocess.Popen(
        cmd,
        cwd=str(UPSTREAM),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
        bufsize=1,
        start_new_session=True,
    )
    summary_lines = []
    last_output_at = [time.monotonic()]
    timeout_reason = [None]
    done = threading.Event()

    def reader():
        with open(log_path, "w", encoding="utf-8", errors="replace") as lf:
            for line in proc.stdout:
                last_output_at[0] = time.monotonic()
                lf.write(line)
                if "invalidDigitCount" in line or "IDELaunchParametersSnapshot" in line:
                    continue
                if IMPORTANT_RE.search(line):
                    s = line.rstrip("\n")
                    print(s, flush=True)
                    summary_lines.append(s)
        done.set()

    def watchdog():
        start_t = time.monotonic()
        while not done.is_set():
            now = time.monotonic()
            if now - start_t > hard_timeout_sec:
                timeout_reason[0] = f"HARD_TIMEOUT({int(hard_timeout_sec)}s)"
                break
            if now - last_output_at[0] > silence_timeout_sec:
                timeout_reason[0] = f"SILENCE_TIMEOUT({int(silence_timeout_sec)}s)"
                break
            done.wait(timeout=2.0)
        if timeout_reason[0] is not None and proc.poll() is None:
            print(f"!!! {timeout_reason[0]} — killing xcodebuild process group !!!", flush=True)
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except Exception:
                pass

    t_reader = threading.Thread(target=reader, daemon=True)
    t_watch = threading.Thread(target=watchdog, daemon=True)
    t_reader.start()
    t_watch.start()

    rc = proc.wait()
    done.set()
    t_reader.join(timeout=10)
    t_watch.join(timeout=5)
    if timeout_reason[0] is not None:
        rc = 124
    return rc, timeout_reason[0], summary_lines


def build_xcodebuild_cmd(only_testing_target, xcresult_path, retry_on_failure=False, is_large=False):
    default_allow = "300" if is_large else "240"
    max_allow = "360" if is_large else "300"
    cmd = [
        "xcodebuild",
        "test-without-building",
        "-xctestrun", XCTESTRUN_PATH,
        "-destination", f"id={SIM_UDID}",
        "-resultBundlePath", str(xcresult_path),
        "-test-timeouts-enabled", "YES",
        "-default-test-execution-time-allowance", default_allow,
        "-maximum-test-execution-time-allowance", max_allow,
        f"-only-testing:{only_testing_target}",
    ]
    if retry_on_failure:
        cmd.extend(["-retry-tests-on-failure", "-test-iterations", "2"])
    return cmd


def resolve_suites():
    if TEST_SUITE == "all":
        return SHARD_TESTS.split()
    if TEST_SUITE == "rerun7":
        return RERUN7_TESTS.split()
    if TEST_SUITE == "rerun_flags":
        return RERUN_FLAGS_TESTS.split()
    if TEST_SUITE == "smoke":
        return ["HermesUITests/LaunchAppearanceUITests", "HermesUITests/BotChatCompactUITests"]
    if TEST_SUITE == "bot":
        return ["HermesUITests/BotChatCompactUITests", "HermesUITests/BotQuickActionUITests"]
    if TEST_SUITE == "chat":
        return ["HermesUITests/InboxUITests", "HermesUITests/NewChatComposerUITests"]
    if TEST_SUITE == "custom":
        return [s for s in re.split(r"[\s,]+", ONLY_TESTING.strip()) if s]
    sys.exit(f"Unknown test_suite: {TEST_SUITE}")


def main():
    suites = resolve_suites()
    if not suites:
        sys.exit("No test suites resolved.")

    print(f"=== Shard {SHARD_NAME} planned suites ({len(suites)}): {', '.join(suites)} ===", flush=True)
    report_entries = []
    all_summary_lines = []
    overall_failed = False
    flushed = [False]

    def flush_reports():
        if flushed[0]:
            return
        flushed[0] = True
        report_path = LOG_DIR / "shard-report.json"
        report_path.write_text(json.dumps(report_entries, indent=2, ensure_ascii=False), encoding="utf-8")
        summary_text = "\n".join(all_summary_lines)
        (LOG_DIR / "summary.txt").write_text(summary_text + "\n", encoding="utf-8")
        with open(STEP_SUMMARY, "a", encoding="utf-8") as sf:
            sf.write("\n### Suite Status\n")
            for e in report_entries:
                sf.write(f"- `{e['suite']}`: **{e['status']}** ({e['elapsed_sec']}s)\n")
                for mr in e["method_results"]:
                    sf.write(f"  - `{mr['method']}`: **{mr['status']}** ({mr['elapsed_sec']}s)\n")
            sf.write("\n### Test Output Summary\n```text\n")
            sf.write(summary_text[-20000:] + "\n```\n")

    atexit.register(flush_reports)

    for suite in suites:
        suite_short = suite.split("/")[-1]
        remaining = SCRIPT_DEADLINE - time.monotonic()
        if remaining < 90:
            msg = f"SKIPPED {suite_short}: shard time budget exhausted"
            print(f"=== {msg} ===", flush=True)
            report_entries.append({
                "shard": SHARD_NAME,
                "suite": suite_short,
                "status": "SKIPPED_BUDGET",
                "elapsed_sec": 0,
                "crashes": [],
                "method_results": [],
            })
            all_summary_lines.append(msg)
            overall_failed = True
            continue

        reset_app_state()
        ensure_mock_backend(suite_short, force_restart=True)
        is_large = suite_short in LARGE_SUITES
        file_timeout = SUITE_TIMEOUT_LARGE if is_large else SUITE_TIMEOUT_DEFAULT
        effective_timeout = min(file_timeout, remaining)

        suite_log = LOG_DIR / f"xcodebuild-{suite_short}.log"
        suite_xcresult = RES_DIR / f"HermesUITests-{SHARD_NAME}-{suite_short}.xcresult"
        if suite_xcresult.exists():
            shutil.rmtree(suite_xcresult, ignore_errors=True)

        print(f"\n=== Running {suite} (hard={int(effective_timeout)}s, silence={SILENCE_TIMEOUT_SEC}s, large={is_large}) ===", flush=True)
        s_start = time.monotonic()
        s_wall_start = time.time()
        rc, timeout_reason, slines = run_streamed_with_watchdog(
            build_xcodebuild_cmd(suite, suite_xcresult, retry_on_failure=True, is_large=is_large),
            suite_log,
            hard_timeout_sec=effective_timeout,
            silence_timeout_sec=SILENCE_TIMEOUT_SEC,
        )
        elapsed = int(time.monotonic() - s_start)
        crashes = check_crash_reports(s_wall_start)
        all_summary_lines.append(f"--- {suite_short} (rc={rc}, timeout={timeout_reason}, {elapsed}s) ---")
        all_summary_lines.extend(slines)

        method_results = []
        if timeout_reason is not None:
            overall_failed = True
            capture_screenshot(f"{suite_short}-timeout")
            terminate_app_and_recover(reboot=True)

            # Degrade to individual test methods so 1 hung test does not block the rest of the file
            methods = discover_test_methods(suite_short)
            print(f"=== Degrading {suite_short} into {len(methods)} isolated method runs ===", flush=True)
            for method in methods:
                if SCRIPT_DEADLINE - time.monotonic() < 45:
                    method_results.append({"method": method, "status": "SKIPPED_BUDGET", "elapsed_sec": 0})
                    continue
                reset_app_state()
                ensure_mock_backend(suite_short, force_restart=True)
                m_xcresult = RES_DIR / f"HermesUITests-{SHARD_NAME}-{suite_short}-{method}.xcresult"
                if m_xcresult.exists():
                    shutil.rmtree(m_xcresult, ignore_errors=True)
                m_log = LOG_DIR / f"xcodebuild-{suite_short}-{method}.log"
                m_start = time.monotonic()
                m_hard = 360 if is_large else METHOD_TIMEOUT_SEC
                m_silence = 240 if is_large else 150
                m_rc, m_to, m_lines = run_streamed_with_watchdog(
                    build_xcodebuild_cmd(f"{suite}/{method}", m_xcresult, retry_on_failure=False, is_large=is_large),
                    m_log,
                    hard_timeout_sec=m_hard,
                    silence_timeout_sec=m_silence,
                )
                m_elapsed = int(time.monotonic() - m_start)
                if m_to is not None:
                    capture_screenshot(f"{suite_short}-{method}-timeout")
                    terminate_app_and_recover(reboot=False)
                    m_status = f"TIMEOUT({m_to})"
                elif m_rc != 0:
                    m_status = f"FAILED(rc={m_rc})"
                else:
                    m_status = "PASSED"
                method_results.append({"method": method, "status": m_status, "elapsed_sec": m_elapsed})
                all_summary_lines.extend(m_lines)

            status = f"DEGRADED_TIMEOUT({timeout_reason})"
        elif rc != 0:
            overall_failed = True
            capture_screenshot(f"{suite_short}-failed")
            status = f"FAILED(rc={rc})"
            print(f"=== {suite_short} FAILED in {elapsed}s — tail of mock-backend.log ===", flush=True)
            print(tail_file(mock_log_path, 30), flush=True)
        else:
            status = "PASSED"
            print(f"=== {suite_short} PASSED in {elapsed}s ===", flush=True)

        report_entries.append({
            "shard": SHARD_NAME,
            "suite": suite_short,
            "status": status,
            "elapsed_sec": elapsed,
            "crashes": crashes,
            "method_results": method_results,
            "failed_lines": [l for l in slines if "failed" in l.lower() or "error:" in l.lower()][:20],
        })

    flush_reports()
    sys.exit(1 if overall_failed else 0)


if __name__ == "__main__":
    main()
