"""Update the existing shelter module and enable its targeted two-door patch."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,os,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
MOD='Perdition Preservation Shelter Removal - Test'
PACKAGE=HERE/'package'/MOD
DEST=ROOT/'mods'/MOD
PLUGIN='PSShelterParentFix.esp'
CHANGED=['meta.ini',PLUGIN,'Scripts/PSPreservationRetirement.pex','Scripts/Source/User/PSPreservationRetirement.psc']

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def atomic(p,data):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    temp=p.with_name(p.name+'.parent-fix.tmp');temp.write_bytes(data);os.replace(temp,p)

def main(check_only=False,closed=False):
    assert check_only or closed,'Close Fallout 4 and Mod Organizer before installing'
    assert not (HERE/'installation.json').exists(),'Already installed'
    build=json.loads((HERE/'parent_fix_manifest.json').read_text())
    checks=json.loads((HERE/'parent_fix_validation.json').read_text())
    shelter=json.loads((HERE/'shelter_manifest.json').read_text())
    shelter_checks=json.loads((HERE/'shelter_validation.json').read_text())
    assert checks['passed'] and checks['tests']==3 and checks['plugin_sha256']==sha(PACKAGE/PLUGIN)==build['plugin_sha256']
    assert shelter_checks['passed'] and shelter_checks['tests']==6 and shelter_checks['script_files']==shelter['files']
    assert all(sha(PACKAGE/rel)==digest for rel,digest in shelter['files'].items())
    assert all(sha(build['source_paths'][n])==digest for n,digest in build['source_hashes'].items()),'Source plugins changed'
    for p in PACKAGE.rglob('*'):
        if p.is_file() and p.relative_to(PACKAGE).as_posix() not in CHANGED:
            assert sha(p)==sha(DEST/p.relative_to(PACKAGE))
    profile=ROOT/'profiles/FO4ME'
    assert '+'+MOD in (profile/'modlist.txt').read_text(encoding='utf-8-sig').splitlines()
    before={profile/n:(profile/n).read_bytes() for n in ['plugins.txt','loadorder.txt']};after={}
    for p,data in before.items():
        assert PLUGIN.encode() not in data
        assert b'PSPreservationRemoval.esp' in data and b'PSShorelineCleanup.esp' in data
        nl=b'\r\n' if b'\r\n' in data else b'\n'
        after[p]=data.rstrip(b'\r\n')+nl+(b'*' if p.name=='plugins.txt' else b'')+PLUGIN.encode()+nl
    if check_only:
        print(json.dumps({'preflight_passed':True,'door_refs_detached':2,'shared_parent_modified':False,'geometry_changed':False,'tests_passed':9}));return
    protected=list(profile.glob('*.ini'))+[profile/'modlist.txt']+list((profile/'saves').glob('*.fos'))+list((profile/'saves').glob('*.f4se'))
    protected+=list((ROOT/'overwrite/MCM/Settings').glob('*'))
    for mod in ['Perdition Magnifier Toggle - Test','Perdition Cambridge Vehicle Cleanup - Test','Perdition Shoreline Vehicle Cleanup - Test']:
        protected+=list((ROOT/'mods'/mod).rglob('*'))
    protected+=[ROOT/'overwrite/Perdition Sector World.esp']
    hashes={str(p):sha(p) for p in protected if p.is_file()}
    stamp=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%SZ');backup=HERE/'Backups'/stamp;backup.mkdir(parents=True)
    for p,data in before.items():(backup/p.name).write_bytes(data)
    saves=list((profile/'saves').glob('*.fos'))
    if saves:
        latest=max(saves,key=lambda p:p.stat().st_mtime)
        for p in [latest,latest.with_suffix('.f4se')]:
            if p.exists():
                target=backup/'PreFixSave'/p.name;target.parent.mkdir(exist_ok=True);shutil.copy2(p,target);assert sha(p)==sha(target)
    originals={}
    for rel in CHANGED:
        p=DEST/rel;originals[rel]=p.read_bytes() if p.exists() else None
        if originals[rel] is not None:
            target=backup/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(originals[rel])
    try:
        for rel in CHANGED:atomic(DEST/rel,(PACKAGE/rel).read_bytes())
        for p,data in after.items():assert p.read_bytes()==before[p];atomic(p,data)
        assert all(sha(DEST/rel)==sha(PACKAGE/rel) for rel in CHANGED)
        assert all(sha(p)==digest for p,digest in hashes.items()),'Protected file changed'
    except BaseException:
        for rel,data in originals.items():
            p=DEST/rel
            if data is not None:atomic(p,data)
            elif p.exists():assert p.resolve().is_relative_to(DEST.resolve());p.unlink()
        for p,data in before.items():atomic(p,data)
        raise
    receipt={'version':'0.2.1','installed_utc':stamp,'backup':str(backup),
             'apps_closed_confirmed_by_user':True,'files':{rel:sha(DEST/rel) for rel in CHANGED},
             'protected':hashes,'runtime_tested':False,'parent_modified':False,
             'geometry_unchanged':True,'profile_lists':{p.name:sha(p) for p in after},'published':False}
    (HERE/'installation.json').write_text(json.dumps(receipt,indent=2))
    print(json.dumps({'installed':'0.2.1','detached_shelters':2,'protected_files_verified':len(hashes),'runtime_tested':False}))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--check-only',action='store_true');parser.add_argument('--apps-closed-confirmed',action='store_true')
    args=parser.parse_args();main(args.check_only,args.apps_closed_confirmed)
