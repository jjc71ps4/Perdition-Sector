"""Remove verified duplicate Perdition build inputs, retaining source and output.

Deletion is restricted to explicitly named old build/fixture folders and one
interrupted download. No installed mod, profile, save, source tree or rollback
backup is eligible. Every duplicate must match a retained original by SHA-256.
"""
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict, Counter
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = Path(r'C:\Perdition Sector')
WORK = Path(r'C:\workspace')
HERE = ROOT / 'Development/Maintenance/Cleanup_20261209'
SANDBOXES = [WORK / n for n in [
    'perdition-lexington-build-20261123',
    'perdition-concord-build-20261123',
    'perdition-cambridge-build-20261204',
    'perdition-shoreline-build-20261204',
    'Perdition_Urban_Update_Fixture_030',
    'Perdition_NT4_Camos_Fixture_016',
    'Perdition_NT4_Channel_Fixture_013',
    'Perdition_Confirmed_Update_Fixture_023',
]]
RESOLVED_SANDBOXES = tuple(s.resolve() for s in SANDBOXES)
INTERRUPTED = ROOT / 'Development/Distribution/Private/Beta-2026.11.20.1/Perdition_Payload_v0.2.0-beta.1.zip.003.interrupted.1795237759393603400'
EXTENSIONS = {'.ba2', '.csg', '.cdx', '.esm', '.esp', '.esl', '.nif',
              '.bgsm', '.bgem', '.dds', '.dll', '.exe', '.database', '.pak',
              '.swf', '.pex', '.seq', '.bk2', '.png', '.jpg', '.zip', '.7z'}
# After reclaiming the large inputs, retain remaining sub-MiB cache files;
# deleting thousands more tiny materials has little space benefit.
MIN_ADDITIONAL_BYTES = 1024 * 1024
SKIP = {'.git', '.codex', '.aws', '.agents', '__pycache__'}
CACHE = {}


def files(root):
    """Never follow symlinks or Windows junctions/reparse points."""
    if not root.is_dir():
        return
    pending = [root]
    while pending:
        folder = pending.pop()
        with os.scandir(folder) as entries:
            for entry in entries:
                stat = entry.stat(follow_symlinks=False)
                if entry.is_symlink() or getattr(stat, 'st_file_attributes', 0) & 0x400:
                    continue
                if entry.is_dir(follow_symlinks=False):
                    if entry.name not in SKIP:
                        pending.append(Path(entry.path))
                elif entry.is_file(follow_symlinks=False):
                    yield Path(entry.path), stat


def safe_target(path):
    absolute = path.resolve(strict=True)
    eligible = path == INTERRUPTED or any(absolute.is_relative_to(s) for s in RESOLVED_SANDBOXES)
    assert eligible, ('Ineligible target', path)
    assert absolute == path.absolute(), ('Redirected target', path)
    # Strict resolution plus equality above rejects redirected parent paths.
    # Avoid repeating root/parent queries for every small mesh and material.
    stat = path.stat(follow_symlinks=False)
    assert not getattr(stat, 'st_file_attributes', 0) & 0x400, ('Reparse point', path)
    assert path.is_file() and path.suffix.lower() not in {'.fos', '.f4se'}
    return absolute


def digest(path):
    st = path.stat()
    key = (str(path).lower(), st.st_size, st.st_mtime_ns, st.st_ino)
    if key not in CACHE:
        h = hashlib.sha256()
        with path.open('rb') as f:
            while data := f.read(8 * 1024 * 1024):
                h.update(data)
        assert path.stat().st_mtime_ns == st.st_mtime_ns and path.stat().st_size == st.st_size
        CACHE[key] = h.hexdigest()
    return CACHE[key]


def guard_live():
    # Metadata inventory of every installed mod/overwrite/profile file. These
    # paths are outside all eligible deletion roots, including their backups.
    return {str(p): [s.st_size, s.st_mtime_ns, s.st_ino]
            for root in [ROOT / 'mods', ROOT / 'overwrite', ROOT / 'profiles',
                         ROOT / 'Development/MagnifierToggle',
                         ROOT / 'Development/ModelWorkbench',
                         ROOT / 'Development/WorldCleanup',
                         ROOT / 'Development/Performance']
            for p, s in files(root)}


def critical_hashes():
    protected = []
    for sub in ['mods', 'overwrite']:
        for p, s in files(ROOT / sub):
            if p.suffix.lower() in {'.esp', '.esm', '.esl', '.pex'} or p.name.lower() == 'sideaimani.dll':
                protected.append(p)
    protected += [p for p, s in files(ROOT / 'profiles')]
    return {str(p): digest(p) for p in protected}


def no_build_running():
    command = "@(Get-Process -Name CreationKit,FO4Edit,FO4EditQuickAutoClean -ErrorAction SilentlyContinue).ProcessName | ConvertTo-Json -Compress"
    result = subprocess.run(['powershell.exe', '-NoProfile', '-Command', command],
                            check=True, capture_output=True, text=True)
    assert not result.stdout.strip(), ('Build/editor is running', result.stdout)


def main():
    HERE.mkdir(parents=True, exist_ok=True)
    assert not (HERE / 'receipt.json').exists(), 'Cleanup already completed'
    no_build_running()
    journal = HERE / 'removed_files.jsonl'
    resumed = journal.exists()
    if resumed:
        before = json.loads((HERE / 'protected_metadata.json').read_text())
        protected = json.loads((HERE / 'protected_hashes.json').read_text())
        assert guard_live() == before, 'Protected files changed before resuming'
        free_before = None  # Do not infer an exact initial free-space reading.
    else:
        free_before = shutil.disk_usage(ROOT).free
        before = guard_live()
        protected = critical_hashes()
        (HERE / 'protected_hashes.json').write_text(json.dumps(protected, indent=2) + '\n')
        (HERE / 'protected_metadata.json').write_text(json.dumps(before, indent=2) + '\n')
    removed = []

    def remove(row, record=True):
        path = Path(row['path'])
        safe_target(path)
        assert path.stat().st_size == row['bytes']
        if row['reason'] == 'verified duplicate build input':
            source = Path(row['retained_original'])
            resolved_source = source.resolve(strict=True)
            assert source.is_file() and not any(resolved_source.is_relative_to(s) for s in RESOLVED_SANDBOXES)
            assert digest(path) == digest(source) == row['sha256']
        else:
            assert path == INTERRUPTED and '.interrupted.' in path.name
            assert datetime.now(timezone.utc).timestamp() - path.stat().st_mtime > 7 * 86400
        # Journal before unlink: an interrupted run still records every target.
        if record:
            with journal.open('a', encoding='utf-8') as out:
                out.write(json.dumps(row) + '\n')
                out.flush()
            # A closed, flushed journal retains the process-interruption record.
            # Avoid a physical disk flush per tiny duplicated mesh/material.
        path.unlink()
        assert not path.exists()
        removed.append(row)
        if len(removed) % 2000 == 0:
            print(json.dumps({'files_removed_so_far': len(removed),
                              'gib_removed_so_far': round(sum(r['bytes'] for r in removed) / 2**30, 3)}), flush=True)

    if resumed:
        lines = journal.read_text(encoding='utf-8').splitlines()
        prior = [json.loads(line) for line in lines]
        assert len({r['path'] for r in prior}) == len(prior), 'Duplicate journal entries'
        for row in prior:
            if Path(row['path']).exists():
                # An interruption between journaling and unlink is recoverable.
                remove(row, record=False)
            else:
                removed.append(row)
        print(json.dumps({'resumed': True, 'previously_removed_files': len(removed)}), flush=True)

    if INTERRUPTED.is_file():
        remove({'path': str(INTERRUPTED), 'bytes': INTERRUPTED.stat().st_size,
                'reason': 'abandoned interrupted download, not a complete release'})
        print(json.dumps({'removed_interrupted_gib': round(removed[-1]['bytes'] / 2**30, 3)}), flush=True)

    # All retained originals live outside the obsolete build/fixture roots.
    index = defaultdict(list)
    for source_root in [ROOT / 'mods', ROOT / 'overwrite', ROOT / 'Development',
                        Path(r'C:\_Fallout 4\Data')]:
        for p, st in files(source_root):
            if p.is_relative_to(HERE) or p.suffix.lower() not in EXTENSIONS:
                continue
            index[(p.name.lower(), st.st_size)].append(p)
    for p in Path(r'C:\_Fallout 4').iterdir():
        if p.is_file() and p.suffix.lower() in EXTENSIONS:
            index[(p.name.lower(), p.stat().st_size)].append(p)
    unmatched = []
    for sandbox in SANDBOXES:
        assert sandbox.resolve().parent == WORK.resolve(), sandbox
        rows = sorted([(p, st) for p, st in files(sandbox)
                       if p.suffix.lower() in EXTENSIONS and st.st_size >= MIN_ADDITIONAL_BYTES],
                      key=lambda x: x[1].st_size, reverse=True)
        count_start = len(removed)
        for path, st in rows:
            candidates = index.get((path.name.lower(), st.st_size), [])
            if not candidates:
                unmatched.append({'path': str(path), 'bytes': st.st_size})
                continue
            target_hash = digest(path)
            for source in candidates:
                if digest(source) != target_hash:
                    continue
                remove({'path': str(path), 'bytes': st.st_size,
                        'reason': 'verified duplicate build input',
                        'retained_original': str(source), 'sha256': target_hash,
                        'links_before': st.st_nlink})
                break
            else:
                unmatched.append({'path': str(path), 'bytes': st.st_size})
        done = removed[count_start:]
        print(json.dumps({'folder': str(sandbox), 'duplicates_removed': len(done),
                          'gib': round(sum(r['bytes'] for r in done) / 2**30, 3)}), flush=True)

    # Reread critical hashes rather than using the pre-cleanup digest cache.
    CACHE.clear()
    after = guard_live()
    assert before == after, 'Installed/source/rollback files changed during cleanup'
    assert all(Path(p).is_file() and digest(Path(p)) == h for p, h in protected.items())
    retained = {r['retained_original']: r['sha256'] for r in removed if 'retained_original' in r}
    assert all(Path(p).is_file() and digest(Path(p)) == h for p, h in retained.items())
    receipt = {'completed_utc': datetime.now(timezone.utc).isoformat(),
               'files_removed': len(removed), 'logical_bytes_removed': sum(r['bytes'] for r in removed),
               'disk_free_before': free_before, 'disk_free_after': shutil.disk_usage(ROOT).free,
               'resumed_from_journal': resumed,
               'minimum_remaining_duplicate_bytes': MIN_ADDITIONAL_BYTES,
               'installed_source_and_rollback_files_unchanged': True,
               'protected_metadata_files': len(before), 'protected_hash_files': len(protected),
               'retained_originals_verified': len(retained), 'unmatched_binary_files_retained': unmatched,
               'scope': [str(s) for s in SANDBOXES], 'interrupted_download': str(INTERRUPTED),
               'sources_saves_mods_profiles_rollback_backups_preserved': True}
    (HERE / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({k: v for k, v in receipt.items() if k not in {'unmatched_binary_files_retained', 'scope'}}), flush=True)


if __name__ == '__main__':
    main()
