#!/usr/bin/env python3
import hashlib, json, os, pathlib, re, sys

roots = ['App', 'Packages', 'Push', 'UITests', 'Hermes.xcodeproj', 'project.yml']
mode, manifest = sys.argv[1], pathlib.Path(sys.argv[2])
def tracked_inputs():
    for name in roots:
        root = pathlib.Path(name)
        if root.is_file():
            yield root
        elif root.is_dir():
            for p in sorted(root.rglob('*')):
                if p.is_file() and not p.is_symlink() and not any(s in ('.git', '.build', 'xcuserdata') for s in p.parts):
                    yield p

def digest(p):
    with p.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def baseline_release_digest(p):
    text = p.read_text()
    if p.as_posix().endswith('HermesNextBuildManifest.swift'):
        patterns = [
            (r'(?m)^([ \t]*static let version = ")1\.0\.36(")
    values = {str(p): [digest(p), p.stat().st_mtime_ns] for p in tracked_inputs()}
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(values, sort_keys=True))
    print(f'Recorded mtimes for {len(values)} generated/checked-out input files')
elif mode in ('restore', 'restore-release'):
    values = json.loads(manifest.read_text())
    restored, different, seen = 0, [], set()
    for p in tracked_inputs():
        seen.add(str(p))
        prev = values.get(str(p))
        if prev is None or prev[0] != digest(p):
            different.append(str(p))
        else:
            os.utime(p, ns=(p.stat().st_atime_ns, prev[1]))
            restored += 1
    print(f'Restored {restored} unchanged input mtimes; {len(different)} unrecognized/different, before edit')
    missing = set(values) - seen
    if mode == 'restore-release':
        expected = {'project.yml', 'Hermes.xcodeproj/project.pbxproj', 'App/HermesNext/HermesNextBuildManifest.swift'}
        if restored == 0 or set(different) != expected or missing:
            raise SystemExit(f'Unexpected release input drift: changed={different}; missing={sorted(missing)}')
        for name in sorted(expected):
            if baseline_release_digest(pathlib.Path(name)) != values[name][0]:
                raise SystemExit(f'Non-version content changed in {name}')
        print('Verified only version/build literals changed in Xcode settings and generated Swift manifest; no other edits')
        sys.exit(0)
    if restored == 0 or different or missing:
        raise SystemExit('Generated input set does not match the warm-up; refusing a misleading A/B: ' + ', '.join(different[:12]))
    file = pathlib.Path('App/HermesNext/HermesNextAboutView.swift')
    before, after = 'Text("HermesNext Customizations")', 'Text("HermesNext Customizations (lab)")'
    text = file.read_text()
    assert text.count(before) == 1 and after not in text
    file.write_text(text.replace(before, after, 1))
    print(f'Applied one deliberate Swift edit: {file}')
else:
    raise SystemExit('Unexpected mode')

, '1.0.35'),
            (r'(?m)^([ \t]*static let build = ")36(")
    values = {str(p): [digest(p), p.stat().st_mtime_ns] for p in tracked_inputs()}
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(values, sort_keys=True))
    print(f'Recorded mtimes for {len(values)} generated/checked-out input files')
elif mode in ('restore', 'restore-release'):
    values = json.loads(manifest.read_text())
    restored, different, seen = 0, [], set()
    for p in tracked_inputs():
        seen.add(str(p))
        prev = values.get(str(p))
        if prev is None or prev[0] != digest(p):
            different.append(str(p))
        else:
            os.utime(p, ns=(p.stat().st_atime_ns, prev[1]))
            restored += 1
    print(f'Restored {restored} unchanged input mtimes; {len(different)} unrecognized/different, before edit')
    missing = set(values) - seen
    if mode == 'restore-release':
        expected = {'project.yml', 'Hermes.xcodeproj/project.pbxproj'}
        if restored == 0 or set(different) != expected or missing:
            raise SystemExit(f'Unexpected release input drift: changed={different}; missing={sorted(missing)}')
        print('Only release build settings changed; no Swift edits')
        sys.exit(0)
    if restored == 0 or different or missing:
        raise SystemExit('Generated input set does not match the warm-up; refusing a misleading A/B: ' + ', '.join(different[:12]))
    file = pathlib.Path('App/HermesNext/HermesNextAboutView.swift')
    before, after = 'Text("HermesNext Customizations")', 'Text("HermesNext Customizations (lab)")'
    text = file.read_text()
    assert text.count(before) == 1 and after not in text
    file.write_text(text.replace(before, after, 1))
    print(f'Applied one deliberate Swift edit: {file}')
else:
    raise SystemExit('Unexpected mode')

, '35'),
        ]
    else:
        patterns = [
            (r'(?m)^([ \t]*MARKETING_VERSION[ \t]*[=:][ \t]*"?)1\.0\.36("?[;]?[ \t]*)
    values = {str(p): [digest(p), p.stat().st_mtime_ns] for p in tracked_inputs()}
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(values, sort_keys=True))
    print(f'Recorded mtimes for {len(values)} generated/checked-out input files')
elif mode in ('restore', 'restore-release'):
    values = json.loads(manifest.read_text())
    restored, different, seen = 0, [], set()
    for p in tracked_inputs():
        seen.add(str(p))
        prev = values.get(str(p))
        if prev is None or prev[0] != digest(p):
            different.append(str(p))
        else:
            os.utime(p, ns=(p.stat().st_atime_ns, prev[1]))
            restored += 1
    print(f'Restored {restored} unchanged input mtimes; {len(different)} unrecognized/different, before edit')
    missing = set(values) - seen
    if mode == 'restore-release':
        expected = {'project.yml', 'Hermes.xcodeproj/project.pbxproj'}
        if restored == 0 or set(different) != expected or missing:
            raise SystemExit(f'Unexpected release input drift: changed={different}; missing={sorted(missing)}')
        print('Only release build settings changed; no Swift edits')
        sys.exit(0)
    if restored == 0 or different or missing:
        raise SystemExit('Generated input set does not match the warm-up; refusing a misleading A/B: ' + ', '.join(different[:12]))
    file = pathlib.Path('App/HermesNext/HermesNextAboutView.swift')
    before, after = 'Text("HermesNext Customizations")', 'Text("HermesNext Customizations (lab)")'
    text = file.read_text()
    assert text.count(before) == 1 and after not in text
    file.write_text(text.replace(before, after, 1))
    print(f'Applied one deliberate Swift edit: {file}')
else:
    raise SystemExit('Unexpected mode')

, '1.0.35'),
            (r'(?m)^([ \t]*CURRENT_PROJECT_VERSION[ \t]*[=:][ \t]*"?)36("?[;]?[ \t]*)
    values = {str(p): [digest(p), p.stat().st_mtime_ns] for p in tracked_inputs()}
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(values, sort_keys=True))
    print(f'Recorded mtimes for {len(values)} generated/checked-out input files')
elif mode in ('restore', 'restore-release'):
    values = json.loads(manifest.read_text())
    restored, different, seen = 0, [], set()
    for p in tracked_inputs():
        seen.add(str(p))
        prev = values.get(str(p))
        if prev is None or prev[0] != digest(p):
            different.append(str(p))
        else:
            os.utime(p, ns=(p.stat().st_atime_ns, prev[1]))
            restored += 1
    print(f'Restored {restored} unchanged input mtimes; {len(different)} unrecognized/different, before edit')
    missing = set(values) - seen
    if mode == 'restore-release':
        expected = {'project.yml', 'Hermes.xcodeproj/project.pbxproj'}
        if restored == 0 or set(different) != expected or missing:
            raise SystemExit(f'Unexpected release input drift: changed={different}; missing={sorted(missing)}')
        print('Only release build settings changed; no Swift edits')
        sys.exit(0)
    if restored == 0 or different or missing:
        raise SystemExit('Generated input set does not match the warm-up; refusing a misleading A/B: ' + ', '.join(different[:12]))
    file = pathlib.Path('App/HermesNext/HermesNextAboutView.swift')
    before, after = 'Text("HermesNext Customizations")', 'Text("HermesNext Customizations (lab)")'
    text = file.read_text()
    assert text.count(before) == 1 and after not in text
    file.write_text(text.replace(before, after, 1))
    print(f'Applied one deliberate Swift edit: {file}')
else:
    raise SystemExit('Unexpected mode')

, '35'),
        ]
    for pattern, old in patterns:
        text, count = re.subn(pattern, lambda m: m.group(1) + old + m.group(2), text)
        if not count:
            raise SystemExit(f'Missing expected release metadata in {p}: {old}')
    return hashlib.sha256(text.encode()).hexdigest()

if mode == 'save':
    values = {str(p): [digest(p), p.stat().st_mtime_ns] for p in tracked_inputs()}
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(values, sort_keys=True))
    print(f'Recorded mtimes for {len(values)} generated/checked-out input files')
elif mode in ('restore', 'restore-release'):
    values = json.loads(manifest.read_text())
    restored, different, seen = 0, [], set()
    for p in tracked_inputs():
        seen.add(str(p))
        prev = values.get(str(p))
        if prev is None or prev[0] != digest(p):
            different.append(str(p))
        else:
            os.utime(p, ns=(p.stat().st_atime_ns, prev[1]))
            restored += 1
    print(f'Restored {restored} unchanged input mtimes; {len(different)} unrecognized/different, before edit')
    missing = set(values) - seen
    if mode == 'restore-release':
        expected = {'project.yml', 'Hermes.xcodeproj/project.pbxproj'}
        if restored == 0 or set(different) != expected or missing:
            raise SystemExit(f'Unexpected release input drift: changed={different}; missing={sorted(missing)}')
        print('Only release build settings changed; no Swift edits')
        sys.exit(0)
    if restored == 0 or different or missing:
        raise SystemExit('Generated input set does not match the warm-up; refusing a misleading A/B: ' + ', '.join(different[:12]))
    file = pathlib.Path('App/HermesNext/HermesNextAboutView.swift')
    before, after = 'Text("HermesNext Customizations")', 'Text("HermesNext Customizations (lab)")'
    text = file.read_text()
    assert text.count(before) == 1 and after not in text
    file.write_text(text.replace(before, after, 1))
    print(f'Applied one deliberate Swift edit: {file}')
else:
    raise SystemExit('Unexpected mode')

