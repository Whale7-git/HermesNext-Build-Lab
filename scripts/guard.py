#!/usr/bin/env python3
import json, urllib.request
from datetime import datetime, timedelta, timezone

api = 'https://api.github.com/repos/Whale7-git/HermesNext/actions/workflows/hermesnext-ios.yml/runs?per_page=20'
rq = urllib.request.Request(api, headers={'User-Agent': 'HermesNext-Build-Lab'})
with urllib.request.urlopen(rq, timeout=15) as response:
    runs = json.load(response)['workflow_runs']
cutoff = datetime.now(timezone.utc) - timedelta(hours=2)
active = []
for r in runs:
    if r['status'] == 'completed':
        continue
    item = f'#{r["run_number"]} ({r["status"]})'
    updated = datetime.fromisoformat(r['updated_at'].replace('Z', '+00:00'))
    if r['status'] == 'queued' and updated < cutoff:
        print(f'Not counted as occupying a Mac: stale queued run {item}, last updated {r["updated_at"]}')
        continue
    active.append(item)
if active:
    raise SystemExit('Production is busy; experiment did not start: ' + ', '.join(active))
print('Production release workflow is idle.')

