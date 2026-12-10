"""Hide unsupported magnifiers using workbench metadata only.

Retain every OMOD, property, attachment point, model and saved FormID. Remove
the unsupported OMODs' menu associations/loose-mod links and their recipes'
created-object links. Edit the effective provider in place so no new plugin
slot, load-order remapping or script/native change is needed.
"""
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict
import argparse
import hashlib
import json
import os
import struct
import subprocess
import sys
import zlib

HERE = Path(__file__).resolve().parent
ROOT = Path(r'C:\Perdition Sector')
sys.path.insert(0, str(ROOT / 'Development/WorldCleanup/v0.1.0'))
from audit_build import inventory
from plugin_io import read_raw, fields, sub, canonical

KEEP = {'mk18.esp:001F8A', 'mk18_deluxe.esp:000043'}
TARGETS = {
    'mk18 armory project 3.esp:000A4D': 'MK18 EXPS3/G33 Black',
    'mk18 armory project 3.esp:000A4F': 'MK18 EXPS3/G33 FDE',
    'mk18 armory project 2.esp:00086A': 'MK18 Aimpoint T2/magnifier',
    'huk_hk416.esp:00CE86': 'HK416 EXPS3/G33 raised',
    'huk_hk416.esp:00D621': 'HK416 EXPS3/G33 folded',
    'fnscar.esp:00087E': 'SCAR EXPS3/magnifier',
    'vd_sigmcxvirtus.esp:000858': 'MCX EOTech Unity magnifier down',
    'vd_sigmcxvirtus.esp:000859': 'MCX EOTech Unity magnifier up',
    'm249.esp:0063AD': 'M249 EOTech magnifier state 1',
    'm249.esp:0063AE': 'M249 EOTech magnifier state 2',
    'm249.esp:01482B': 'MK46 EOTech magnifier state 1',
    'm249.esp:01482C': 'MK46 EOTech magnifier state 2',
    # The laser-gun replacer disguises G33 meshes as vanilla scope choices.
    'fallout4.esm:2492B4': 'Laser-gun MK18 replacer short recon G33',
    'fallout4.esm:187801': 'Laser-gun MK18 replacer short night-vision G33',
    'fallout4.esm:187800': 'Laser-gun MK18 replacer medium night-vision G33',
    'fallout4.esm:1877FD': 'Laser-gun MK18 replacer short scope G33',
    'fallout4.esm:1877FC': 'Laser-gun MK18 replacer medium scope G33',
}
assert KEEP.isdisjoint(TARGETS)
REMOVE = {'OMOD': {'MNAM', 'LNAM'}, 'COBJ': {'CNAM'}}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.optic-menu.tmp')
    temp.write_bytes(data)
    os.replace(temp, path)


def records(data):
    """Preserve record headers and decompressed payload for exact diff checks."""
    result = {}

    def walk(start, end):
        while start < end:
            sig, size, flags, fid = struct.unpack_from('<4sIII', data, start)
            header = data[start:start + 24]
            if sig == b'GRUP':
                walk(start + 24, start + size)
                start += size
                continue
            raw = data[start + 24:start + 24 + size]
            body = zlib.decompress(raw[4:]) if flags & 0x40000 else raw
            key = (sig.decode(), fid)
            assert key not in result
            result[key] = (header[:4] + header[8:], list(fields(body)))
            start += 24 + size
        assert start == end

    walk(0, len(data))
    return result


def transform(data, changes):
    seen = set()

    def walk(start, end):
        out = []
        while start < end:
            sig, size, flags, fid = struct.unpack_from('<4sIII', data, start)
            header = data[start:start + 24]
            if sig == b'GRUP':
                body = walk(start + 24, start + size)
                out.append(header[:4] + struct.pack('<I', len(body) + 24) + header[8:] + body)
                start += size
                continue
            raw = data[start + 24:start + 24 + size]
            key = (sig.decode(), fid)
            if key in changes:
                body = zlib.decompress(raw[4:]) if flags & 0x40000 else raw
                ff = list(fields(body))
                assert any(t in REMOVE[key[0]] for t, _ in ff), key
                body = b''.join(sub(t, v) for t, v in ff if t not in REMOVE[key[0]])
                raw = struct.pack('<I', len(body)) + zlib.compress(body, 9) if flags & 0x40000 else body
                header = header[:4] + struct.pack('<I', len(raw)) + header[8:]
                seen.add(key)
            out.append(header + raw)
            start += 24 + size
        assert start == end
        return b''.join(out)

    output = walk(0, len(data))
    assert seen == set(changes)
    before, after = records(data), records(output)
    assert before.keys() == after.keys(), 'No forms may be added or deleted'
    assert {k for k in before if before[k] != after[k]} == seen
    for key in before:
        h, ff = before[key]
        expected = [(t, v) for t, v in ff if t not in REMOVE[key[0]]] if key in seen else ff
        assert after[key] == (h, expected), key
    return output


def audit():
    _, order, paths = inventory()
    winners = {}
    for name in order:
        for r in read_raw(paths[name], {'OMOD', 'COBJ'}):
            if r['sig'] in {'OMOD', 'COBJ'}:
                winners[(r['sig'], r['key'])] = r
    optics = {key: winners[('OMOD', key)] for key in TARGETS}
    assert all(not r['flags'] & 0x20 for r in optics.values())
    recipes = {}
    keep_recipes = {}
    for (sig, key), r in winners.items():
        if sig != 'COBJ' or 'CNAM' not in r['d'] or r['flags'] & 0x20:
            continue
        target = canonical(struct.unpack('<I', r['d']['CNAM'])[0], r['masters'], r['plugin'])
        if target in TARGETS:
            recipes[key] = (r, target)
        elif target in KEEP:
            keep_recipes[key] = r
    assert {t for r, t in recipes.values()} == set(TARGETS), 'Each hidden optic must have a known recipe'
    assert set(keep_recipes) == {'mk18.esp:001F8B', 'mk18_deluxe.esp:00001F'}
    return order, paths, winners, optics, recipes, keep_recipes


def protected_files():
    paths = list((ROOT / 'mods/Perdition Magnifier Toggle - Test').rglob('*'))
    paths += list((ROOT / 'profiles/FO4ME').glob('*.txt'))
    paths += list((ROOT / 'profiles/FO4ME').glob('*.ini'))
    paths += list((ROOT / 'overwrite/MCM/Settings').glob('*'))
    paths += list((ROOT / 'profiles/FO4ME/saves').glob('*.fos'))
    paths += list((ROOT / 'profiles/FO4ME/saves').glob('*.f4se'))
    for mod in ['Perdition Cambridge Vehicle Cleanup - Test',
                'Perdition Shoreline Vehicle Cleanup - Test',
                'Perdition Preservation Shelter Removal - Test']:
        paths += list((ROOT / 'mods' / mod).rglob('*'))
    paths.append(ROOT / 'overwrite/Perdition Sector World.esp')
    return {str(p): sha(p.read_bytes()) for p in paths if p.is_file()}


def build():
    assert not (HERE / 'installation.json').exists(), 'Already installed'
    order, paths, winners, optics, recipes, keep_recipes = audit()
    changes = defaultdict(dict)
    details = []
    for key, r in optics.items():
        assert {'MNAM', 'LNAM'} <= set(r['d']), key
        changes[paths[r['plugin']]][('OMOD', r['fid'])] = key
        details.append({'kind': 'OMOD', 'key': key, 'name': TARGETS[key],
                        'provider': str(paths[r['plugin']]),
                        'removed_fields': sorted(REMOVE['OMOD']),
                        'data_sha256': sha(r['d']['DATA'])})
    preserved_master_recipes = []
    for key, (r, target) in recipes.items():
        # Vanilla laser-gun recipes are outside this editable project. Their
        # replacement optics are hidden by removing OMOD menu associations
        # and loose-item links; leave the original master recipes intact.
        if not paths[r['plugin']].resolve().is_relative_to(ROOT.resolve()) or paths[r['plugin']].suffix.lower() in {'.esm', '.esl'}:
            assert target.startswith('fallout4.esm:'), target
            preserved_master_recipes.append({'recipe': key, 'optic': target,
                                             'hidden_by': 'OMOD.MNAM and LNAM removal'})
            continue
        changes[paths[r['plugin']]][('COBJ', r['fid'])] = key
        details.append({'kind': 'COBJ', 'key': key, 'optic': target,
                        'provider': str(paths[r['plugin']]), 'removed_fields': ['CNAM']})
    planned = []
    for path, rr in changes.items():
        assert path.resolve().is_relative_to(ROOT.resolve())
        assert not path.suffix.lower() in {'.esm', '.esl'}, 'Do not edit masters'
        before = path.read_bytes()
        after = transform(before, rr)
        staged = HERE / 'package' / path.relative_to(ROOT)
        staged.parent.mkdir(parents=True, exist_ok=True)
        staged.write_bytes(after)
        # Independent streaming parser must agree with byte-level verification.
        parsed = {r['key']: r for r in read_raw(staged, {'OMOD', 'COBJ'})}
        for (sig, fid), key in rr.items():
            assert parsed[key]['sig'] == sig
            assert REMOVE[sig].isdisjoint(parsed[key]['d'])
            if sig == 'OMOD':
                assert parsed[key]['d']['DATA'] == optics[key]['d']['DATA']
        planned.append({'path': str(path), 'staged': str(staged),
                        'before_sha256': sha(before), 'after_sha256': sha(after),
                        'changed_records': list(rr.values())})
    retained = {}
    for key in KEEP:
        r = winners[('OMOD', key)]
        retained[key] = {'provider': str(paths[r['plugin']]), 'blob_sha256': sha(r['blob'])}
    for key, r in keep_recipes.items():
        retained[key] = {'provider': str(paths[r['plugin']]), 'blob_sha256': sha(r['blob'])}
    result = {'version': '0.1.0', 'built_utc': datetime.now(timezone.utc).isoformat(),
              'scope': 'Hide all unverified magnifiers; retain only accepted original MK18 pair',
              'hidden_optics': len(optics), 'hidden_recipes': len(recipes) - len(preserved_master_recipes),
              'preserved_master_recipes': preserved_master_recipes,
              'details': details, 'files': planned, 'retained': retained,
              'source_plugins': {str(paths[n]): sha(paths[n].read_bytes()) for n in order},
              'protected': protected_files(), 'records_and_headers_preserved': True,
              'runtime_tested': False, 'validation_passed': True,
              'primary_format_reference': 'https://github.com/TES5Edit/TES5Edit/blob/dev-4.1.6/Core/wbDefinitionsFO4.pas'}
    (HERE / 'manifest.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ['hidden_optics', 'hidden_recipes', 'validation_passed', 'runtime_tested']}))
    print(json.dumps({'plugins_patched': len(planned), 'working_omod_and_recipe_records_retained': len(retained)}))


def check_apps_closed():
    # Read-only process query, with no dependency on user-supplied stale closure.
    command = "@(Get-Process -Name Fallout4,ModOrganizer,CreationKit,FO4Edit -ErrorAction SilentlyContinue).ProcessName | ConvertTo-Json -Compress"
    result = subprocess.run(['powershell.exe', '-NoProfile', '-Command', command],
                            check=True, capture_output=True, text=True)
    assert not result.stdout.strip(), 'Close Fallout 4, Mod Organizer and editors before installation: ' + result.stdout


def install():
    assert not (HERE / 'installation.json').exists(), 'Already installed'
    m = json.loads((HERE / 'manifest.json').read_text())
    assert m['validation_passed']
    check_apps_closed()
    for path, digest in (m['source_plugins'] | m['protected']).items():
        assert sha(Path(path).read_bytes()) == digest, ('Source changed', path)
    for row in m['files']:
        assert sha(Path(row['staged']).read_bytes()) == row['after_sha256']
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%SZ')
    backup = HERE / 'Backups' / stamp
    before = {}
    for row in m['files']:
        path = Path(row['path'])
        data = path.read_bytes()
        assert sha(data) == row['before_sha256']
        before[path] = data
        target = backup / path.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        assert sha(target.read_bytes()) == sha(data)
    applied = []
    try:
        check_apps_closed()
        for row in m['files']:
            path = Path(row['path'])
            assert path.read_bytes() == before[path]
            atomic(path, Path(row['staged']).read_bytes())
            applied.append(path)
            assert sha(path.read_bytes()) == row['after_sha256']
        for path, digest in m['protected'].items():
            assert sha(Path(path).read_bytes()) == digest, ('Protected file changed', path)
        for row in m['files']:
            expected = transform(before[Path(row['path'])], {
                (r['sig'], r['fid']): r['key']
                for r in read_raw(backup / Path(row['path']).relative_to(ROOT), {'OMOD', 'COBJ'})
                if r['key'] in row['changed_records']
            })
            assert Path(row['path']).read_bytes() == expected
        for key, row in m['retained'].items():
            r = next(r for r in read_raw(row['provider'], {'OMOD', 'COBJ'}) if r['key'] == key)
            assert sha(r['blob']) == row['blob_sha256'], key
    except BaseException:
        for path in reversed(applied):
            atomic(path, before[path])
        raise
    receipt = {'version': m['version'], 'installed_utc': stamp, 'backup': str(backup),
               'files': m['files'], 'protected_files_verified': len(m['protected']),
               'retained_working_records_verified': list(m['retained']),
               'apps_closed_verified_from_process_list': True,
               'hidden_optics': m['hidden_optics'], 'hidden_recipes': m['hidden_recipes'],
               'runtime_tested': False, 'published': False}
    (HERE / 'installation.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({k: v for k, v in receipt.items() if k not in {'files', 'retained_working_records_verified'}}))


def restore():
    m = json.loads((HERE / 'installation.json').read_text())
    check_apps_closed()
    for row in m['files']:
        assert sha(Path(row['path']).read_bytes()) == row['after_sha256'], 'File changed since cleanup; manual merge needed'
        assert sha((Path(m['backup']) / Path(row['path']).relative_to(ROOT)).read_bytes()) == row['before_sha256']
    for row in m['files']:
        atomic(Path(row['path']), (Path(m['backup']) / Path(row['path']).relative_to(ROOT)).read_bytes())
        assert sha(Path(row['path']).read_bytes()) == row['before_sha256']
    (HERE / 'restoration.json').write_text(json.dumps({'restored_utc': datetime.now(timezone.utc).isoformat(), 'backup': m['backup']}, indent=2))
    print('Restored original workbench options from verified backups.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['build', 'install', 'restore'])
    getattr_args = parser.parse_args()
    {'build': build, 'install': install, 'restore': restore}[getattr_args.action]()
