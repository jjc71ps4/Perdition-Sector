"""Package installed recent revisions over the verified public update chain."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,shutil,sys,zipfile

ROOT=Path(r'C:\Perdition Sector');HERE=Path(__file__).resolve().parent
PUBLIC=HERE/'Public';SETUP=ROOT/'Development/Installer/v0.2.6-beta.1'
TAG='updates-2026.12.10.1';UPDATE='cambridge-magnifier-0.3.1';PREFIX='release/recent-updates-2026.12.10/'
NEW_MODS=['Garden of Eden Papyrus Script Extender 23.8 - Perdition',
          'Perdition Magnifier Toggle - Test','Perdition Cambridge Vehicle Cleanup - Test',
          'Perdition Preservation Shelter Removal - Test','Perdition Shoreline Vehicle Cleanup - Test']
NEW_PLUGINS=['Perdition Magnifier Toggle.esp','PSCambridgeCleanup.esp','PSPreservationRemoval.esp','PSShorelineCleanup.esp','PSShelterParentFix.esp']

def sha(data):return hashlib.sha256(data).hexdigest()
def write(rel,text):
    p=PUBLIC/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8',newline='\n')
def gitsha(data):return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()

def main():
    original=(HERE/'beta-v2.baseline.json').read_bytes()
    assert gitsha(original)=='40cb65d69c07dced109b02698243fddab3a91203'
    baseline=json.loads(original)
    snapshot=json.loads((ROOT/'Development/Distribution/Private/Beta-2026.11.20.1/snapshot_inventory.json').read_text())
    published={r['path'].lower():r for r in snapshot}
    for u in baseline['updates']:
        for r in u['files']:published[r['path'].lower()]=r
    selected={}
    for mod in NEW_MODS:
        for p in (ROOT/'mods'/mod).rglob('*'):
            if p.is_file() and p.suffix.lower() not in {'.pdb','.log','.bak','.tmp'}:
                selected[p.relative_to(ROOT).as_posix()]=p
    menu=json.loads((ROOT/'Development/ModelWorkbench/MK18/OpticMenuCleanup/v0.1.0/installation.json').read_text())
    assert menu['hidden_optics']==17
    for row in menu['files']:
        p=Path(row['path']);assert sha(p.read_bytes())==row['after_sha256'];selected[p.relative_to(ROOT).as_posix()]=p
    # Installed accepted native/script files must match the accepted receipt.
    accepted=json.loads((ROOT/'Development/MagnifierToggle/v0.1.8/installation.json').read_text())
    for rel,digest in accepted['files'].items():assert sha((ROOT/'mods/Perdition Magnifier Toggle - Test'/rel).read_bytes())==digest
    sys.path.insert(0,str(ROOT/'Development/WorldCleanup/v0.1.0'))
    from plugin_io import read_raw
    order=[s[1:] for s in (ROOT/'profiles/FO4ME/plugins.txt').read_text(encoding='utf-8-sig').splitlines() if s.startswith('*')]
    available={s.lower() for s in order}|{'fallout4.esm','dlcrobot.esm','dlcworkshop01.esm','dlccoast.esm','dlcworkshop02.esm','dlcworkshop03.esm','dlcnukaworld.esm'}
    definitions=[];archive=HERE/'Perdition_Cambridge_Magnifier_v0.3.1.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as z:
        for rel,p in sorted(selected.items()):
            assert rel.startswith(('mods/','overwrite/')) and not any(x in rel.lower() for x in ['/saves/','.fos','.f4se','/mcm/settings/'])
            data=p.read_bytes();digest=sha(data);old=published.get(rel.lower())
            if old and old['sha256']==digest:continue
            if p.suffix.lower() in {'.esp','.esm','.esl'}:
                head=next(read_raw(p,set()));assert {m.lower() for m in head['masters']}<=available,(rel,'missing masters')
            info=zipfile.ZipInfo(rel,(2026,12,10,12,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16
            z.writestr(info,data)
            definitions.append({'path':rel,'bytes':len(data),'sha256':digest,'previous_sha256':old['sha256'] if old else ''})
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(definitions)
        for r in definitions:assert sha(z.read(r['path']))==r['sha256']
    # New mods insert at the top in declaration order, so list them from lower
    # to higher priority. Keep the dependency below the accepted native bridge.
    update={'id':UPDATE,'name':'Cambridge cleanup, shelter retirement and accepted magnifier refinements',
            'minimum_updater_version':'0.2.3-beta.1','url':f'https://github.com/jjc71ps4/Perdition-Sector/releases/download/{TAG}/{archive.name}',
            'bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes()),'files':definitions,
            'profile_changes':{'schema_version':1,'enable_mods':NEW_MODS,'disable_mods':[], 'enable_plugins':NEW_PLUGINS,'settings':[]}}
    index={**baseline,'updates':baseline['updates']+[update]}
    # Canonical public channel is switched only by Actions after asset validation.
    write(PREFIX+'beta-v2.candidate.json',json.dumps(index,indent=2)+'\n')
    (HERE/'beta-v2.candidate.json').write_text(json.dumps(index,indent=2)+'\n')
    notes='''# Perdition Sector - recent revisions and installer credits

- Installer 0.2.6-beta.1 adds a searchable, scrollable offline Credits window.
  Credits include all 255 modlist entries, original source links, traced creator
  and plugin-header credits, and additional contributors from original descriptions.
  Unresolved original authors and local integration are identified separately.
- Retain the accepted original MK18 EXPS3/G33 toggle, synchronized zoom and ADS
  camera distance, intact weapon model, and partially used magazine preservation.
- Hide 17 unsupported magnifier workbench entries while retaining the two states
  and recipes required by the working MK18 combination.
- Cambridge static vehicle cleanup with rebuilt native geometry/collision/previs.
- Remove the reported shoreline bus with its native visibility-group rebuild.
- Retire preservation shelters globally, including the two Cambridge shelters
  whose enable-state parent prevented individual retirement.

Existing installations: close Fallout 4 and Mod Organizer, then run
**Update Perdition Sector.cmd**. Fully restart Fallout 4 after updating the native
magnifier bridge. The existing updater supports this update.

New players: download the 0.2.6-beta.1 installer below. The Credits button is
available before installation; credits are bundled and do not require a connection.
Steam ownership, compatible-runtime requirements and the optional ENB remain.

The game assets are incremental release downloads. The base snapshot is retained.
Saves and personal control bindings are not included in the update. Source/record
checks and installer fixtures pass; a complete Steam sign-in/download installation
on a separate PC is not claimed. The user reports the recent updates are working
well; this is not an exhaustive all-cell collision or all-weapon runtime test.
'''
    write(PREFIX+'RELEASE_NOTES.md',notes)
    # Keep the public landing page current without duplicating the large payload.
    readme=f'''# Perdition Sector

Faust's tactical horror campaign for Fallout 4.

## Install

1. Download [Perdition Sector Setup 0.2.6-beta.1](https://github.com/jjc71ps4/Perdition-Sector/releases/download/{TAG}/Perdition_Sector_Installer_v0.2.6-beta.1_Beta.zip).
2. Extract the ZIP and run `PerditionSetup.exe`.
3. Choose an existing Fallout 4 1.10.163 installation with all six DLCs, or let
   setup download compatible depots using your Steam account.
4. Use the **Credits** button to browse or search the bundled credits at any time.

New installations apply the current incremental update channel automatically.
Existing players: close Fallout 4 and Mod Organizer, run **Update Perdition Sector.cmd**,
then fully restart the game. Personal saves and bindings are preserved.

## Recent updates

- Working original MK18 EXPS3/G33 toggle, correct zoom/ADS distance and magazine preservation.
- Unsupported magnifier choices hidden from workbenches.
- Cambridge vehicle cleanup and shoreline bus removal with native optimization rebuilds.
- Preservation shelter retirement, including parent-controlled Cambridge instances.
- Previous Concord/Lexington repairs, ultrawide intro correction and NT4 camos retained.

See [credits](CREDITS.md), [release notes](RELEASE_NOTES.md), and [update channel](updates/README.md).
Credits distinguish original authors, included header credits and local edits;
unresolved attribution is labeled. Third-party work remains the work of its creators.

This beta requires the compatible Fallout 4 runtime and all six DLCs. Unresolved
grass rendering and NVG precipitation visibility remain under investigation.
The GitHub Source code ZIP contains development source; use the installer for play.
'''
    write(PREFIX+'README.next.md',readme)
    write(PREFIX+'CHANNEL_README.next.md',f'''# Perdition Sector updates

Current installer: **0.2.6-beta.1**, with offline searchable credits.
Current game revision: **{UPDATE}**. All earlier update entries are retained.

Close Fallout 4 and Mod Organizer, run `Update Perdition Sector.cmd`, then restart.
The update preserves saves and personal keybinds. Files are size/SHA-256 checked;
existing file modifications are guarded and backed up by the updater.
The base snapshot is not reuploaded. See the root README and release notes.
''')
    summary={'tag':TAG,'update_id':UPDATE,'files':len(definitions),'archive_bytes':archive.stat().st_size,
             'archive_sha256':update['sha256'],'baseline_channel_sha256':sha(original),
             'new_mods':NEW_MODS,'new_plugins':NEW_PLUGINS,'profile_changes':update['profile_changes'],
             'accepted_native_sha256':accepted['files']['F4SE/Plugins/SideAimAni.dll'],
             'working_optic_and_recipe_records_retained':menu['retained_working_records_verified'],
             'base_snapshot_reuploaded':False,'save_files_packaged':False,'personal_keybinds_packaged':False}
    (HERE/'build_manifest.json').write_text(json.dumps(summary,indent=2)+'\n')
    write(PREFIX+'build_manifest.json',json.dumps(summary,indent=2)+'\n')
    # Publish authored source only. Exclude machine-specific receipts, saved game
    # inventories, proprietary input archives, generated assets and credentials.
    for area,dest in [('MagnifierToggle','magnifier'),('WorldCleanup','world-cleanup')]:
        for p in (ROOT/'Development'/area).rglob('*'):
            if p.is_file() and p.suffix.lower() in {'.py','.psc','.cpp','.h','.asm','.md'} and not {'Backups','__pycache__','decompiled'}.intersection(p.parts):
                write('tools/'+dest+'/'+p.relative_to(ROOT/'Development'/area).as_posix(),p.read_text(encoding='utf-8-sig'))
    optic=ROOT/'Development/ModelWorkbench/MK18/OpticMenuCleanup/v0.1.0'
    for name in ['cleanup_optic_menu.py','README.md']:write('tools/optic-menu/'+name,(optic/name).read_text(encoding='utf-8-sig'))
    for name in ['asset_io.py']:write('tools/world-cleanup/shared/'+name,(ROOT/'Development/ModelWorkbench/MK18/v0.1.0'/name).read_text())
    write('tools/maintenance/space_cleanup_20261209.py',(ROOT/'Development/Maintenance/space_cleanup_20261209.py').read_text())
    write(PREFIX+'build_update.py',Path(__file__).read_text())
    write('tools/credits/build_credits.py',(HERE/'build_credits.py').read_text())
    write('tools/credits/credits_web_facts.json',(HERE/'credits_web_facts.json').read_text())
    write(PREFIX+'credits_validation.json',(HERE/'credits_validation.json').read_text())
    print(json.dumps(summary))

if __name__=='__main__':main()
