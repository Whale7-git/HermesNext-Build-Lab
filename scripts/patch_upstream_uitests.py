#!/usr/bin/env python3
"""Pre-build adaptation patches for upstream UITests/*.swift in HermesNext-Build-Lab.

Keeps Whale7-git/HermesNext untouched while adapting upstream UITests in the
ephemeral CI checkout to match HermesNext's intentional customizations and CI timing:
1. ProcessesUITests & RequestCardUITests: scope `Send` button queries away from
   the iOS soft-keyboard `.send` return key added by `keyboard_send`.
2. ProcessesUITests: exclude the composer's floating chip (`"..., running in the background"`)
   from `processStep`, which can appear once one of the two processes finishes on slower CI.
3. BotQuickActionUITests: match `HermesNext Dev` (or `Hermes Dev`) on Home Screen.
4. GatewaySwitcherUITests: use `localhost` for the second mock gateway so it does
   not trigger `#154` same-baseURL gateway deduplication.
"""
from __future__ import annotations

import pathlib
import sys


NON_KEYBOARD_SEND = (
    'app.buttons.matching(NSPredicate(format: "label == \'Send\' AND identifier != \'Send\'")).firstMatch'
)


def patch_file(path: pathlib.Path, replacements: list[tuple[str, str]], label: str) -> None:
    if not path.is_file():
        print(f"[patch_upstream_uitests] SKIP {label}: {path} not found", flush=True)
        return
    text = path.read_text(encoding="utf-8")
    changed = False
    for old, new in replacements:
        if new in text:
            continue
        count = text.count(old)
        if count == 0:
            print(f"[patch_upstream_uitests] WARN {label}: anchor not found in {path.name}", flush=True)
            continue
        text = text.replace(old, new)
        changed = True
        print(f"[patch_upstream_uitests] OK   {label}: replaced {count} occurrence(s) in {path.name}", flush=True)
    if changed:
        path.write_text(text, encoding="utf-8")


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit("Usage: patch_upstream_uitests.py <upstream_root>")
    root = pathlib.Path(sys.argv[1])

    patch_file(
        root / "UITests/ProcessesUITests.swift",
        [
            ('app.buttons["Send"]', NON_KEYBOARD_SEND),
            (
                'NSPredicate(format: "label BEGINSWITH \'Docs site,\' OR label BEGINSWITH \'Release build,\'")',
                'NSPredicate(format: "(label BEGINSWITH \'Docs site,\' OR label BEGINSWITH \'Release build,\') AND NOT (label CONTAINS \'running in the background\')")',
            ),
        ],
        "ProcessesUITests keyboard_send & chip exclusion",
    )
    patch_file(
        root / "UITests/RequestCardUITests.swift",
        [('app.buttons["Send"]', NON_KEYBOARD_SEND)],
        "RequestCardUITests keyboard_send",
    )
    patch_file(
        root / "UITests/BotQuickActionUITests.swift",
        [
            (
                'springboard.icons.matching(identifier: "Hermes Dev")',
                'springboard.icons.matching(NSPredicate(format: "identifier == \'HermesNext Dev\' OR identifier == \'Hermes Dev\'"))',
            ),
        ],
        "BotQuickActionUITests app display name",
    )
    patch_file(
        root / "UITests/GatewaySwitcherUITests.swift",
        [
            (
                'address.typeText(setting("HermesMockGateway", "http://127.0.0.1:18642"))',
                'address.typeText(setting("HermesMockGateway", "http://127.0.0.1:18642").replacingOccurrences(of: "127.0.0.1", with: "localhost"))',
            ),
        ],
        "GatewaySwitcherUITests #154 dedup host",
    )


if __name__ == "__main__":
    main()
