"""Install both validated cleanup modules as separate reversible MO2 overrides."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,os,shutil,subprocess,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PACKAGE=HERE/'package'
BUILD=Path(r'C:\workspace\perdition-shoreline-build-20261204')
SHORE='Perdition Shoreline Vehicle Cleanup - Test'
SHELTERS='Perdition Preservation Shelter Removal - Test'
PLUGINS=['PSPreservationRemoval.esp','PSShorelineCleanup.esp']

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def atomic(path,data):
    path=Path(path);temp=path.with_name(path.name+'.cleanup.tmp')
    temp.write_bytes(data);os.replace(temp,path)

def process_check():
    script="$p=Get-Process -Name Fallout4,ModOrganizer -ErrorAction SilentlyContinue; if($p){$p.ProcessName | ConvertTo-Json -Compress}"
    result=subprocess.run(['powershell.exe','-NoProfile','-Command',script],capture_output=True,text=True,timeout=30)
    assert not result.stdout.strip(),'Close Fallout 4 and Mod Organizer before installing: '+result.stdout.strip()

def validate():
    shelter=json.loads((HERE/'shelter_manifest.json').read_text())
    checks=json.loads((HERE/'shelter_validation.json').read_text())
    build=json.loads((HERE/'build_manifest.json').read_text())
    stage=json.loads((BUILD/'stage.json').read_text())
    assert checks['passed'] and checks['tests']==6 and checks['script_files']==shelter['files']
    assert build['removed_references']==['fallout4.esm:0B4568'] and len(build['cells'])==9
    assert build['material_validation']['all_variants_verified']
    assert sha(PACKAGE/SHORE/'PSShorelineCleanup.esp')==build['plugin_sha256']
    assert all(sha(PACKAGE/SHORE/rel)==m['sha256'] for rel,m in build['assets'].items())
    assert all(sha(PACKAGE/SHELTERS/rel)==digest for rel,digest in shelter['files'].items())
    assert all(sha(stage['paths'][n])==digest for n,digest in build['source_hashes'].items()),'World sources changed during build'
    for manifest in [ROOT/'Development/Performance'/v/'build_manifest.json' for v in ['v0.1.1','v0.2.0','v0.3.0']]+[HERE.parent/'v0.1.0/build_manifest.json']:
        if manifest.exists():
            old=json.loads(manifest.read_text())
            assert not set(old.get('assets',{}))&set(build['assets']),'Asset overlap with accepted repair '+str(manifest)
    return shelter,build

def main(check_only=False):
    assert not (HERE/'installation.json').exists(),'Already installed; see installation.json'
    shelter,build=validate()
    profile=ROOT/'profiles/FO4ME'
    before={profile/n:(profile/n).read_bytes() for n in ['modlist.txt','plugins.txt','loadorder.txt']}
    after={}
    for p,data in before.items():
        assert all(name.encode() not in data for name in PLUGINS+[SHORE,SHELTERS])
        nl=b'\r\n' if b'\r\n' in data else b'\n'
        if p.name=='modlist.txt':
            lines=data.splitlines(keepends=True)
            after[p]=lines[0]+b'+'+SHORE.encode()+nl+b'+'+SHELTERS.encode()+nl+b''.join(lines[1:])
        else:
            after[p]=data.rstrip(b'\r\n')+nl+b''.join((b'*' if p.name=='plugins.txt' else b'')+name.encode()+nl for name in PLUGINS)
    assert all(not (ROOT/'mods'/name).exists() for name in [SHELTERS,SHORE])
    if check_only:
        print(json.dumps({'install_preflight_passed':True,'shelters':len(shelter['known_shelters']),'bus_removals':1,'cells_rebuilt':9,'native_assets':len(build['assets'])}))
        return
    process_check()
    protected=list(profile.glob('*.ini'))+list((profile/'saves').glob('*.fos'))+list((profile/'saves').glob('*.f4se'))
    protected+=list((ROOT/'overwrite/MCM/Settings').glob('*'))
    protected+=list((ROOT/'mods/Perdition Magnifier Toggle - Test').rglob('*'))
    protected+=[ROOT/'overwrite/Perdition Sector World.esp',ROOT/'mods/Perdition Cambridge Vehicle Cleanup - Test/PSCambridgeCleanup.esp']
    hashes={str(p):sha(p) for p in protected if p.is_file()}
    stamp=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%SZ')
    backup=HERE/'Backups'/stamp;backup.mkdir(parents=True)
    for p,data in before.items():(backup/p.name).write_bytes(data)
    saves=list((profile/'saves').glob('*.fos'))
    save_backup=None
    if saves:
        latest=max(saves,key=lambda p:p.stat().st_mtime)
        save_backup=backup/'PreCleanupSave';save_backup.mkdir()
        for p in [latest,latest.with_suffix('.f4se')]:
            if p.exists():
                shutil.copy2(p,save_backup/p.name)
                assert sha(save_backup/p.name)==sha(p)
    installed=[]
    try:
        for name in [SHELTERS,SHORE]:
            dest=(ROOT/'mods'/name).resolve()
            assert dest.parent==(ROOT/'mods').resolve()
            installed.append(dest);shutil.copytree(PACKAGE/name,dest)
        for p,data in after.items():
            assert p.read_bytes()==before[p],'Profile changed during install'
            atomic(p,data)
        assert all(sha(p)==digest for p,digest in hashes.items()),'Protected file changed during install'
        deployed={}
        for name in [SHELTERS,SHORE]:
            deployed[name]={p.relative_to(ROOT/'mods'/name).as_posix():sha(p) for p in (ROOT/'mods'/name).rglob('*') if p.is_file()}
            assert deployed[name]=={p.relative_to(PACKAGE/name).as_posix():sha(p) for p in (PACKAGE/name).rglob('*') if p.is_file()}
    except BaseException:
        for p,data in before.items():atomic(p,data)
        for dest in installed:
            if not dest.exists():continue
            target=(backup/'Incomplete'/dest.name).resolve()
            assert dest.parent==(ROOT/'mods').resolve() and target.is_relative_to(backup.resolve())
            target.parent.mkdir(parents=True,exist_ok=True);os.replace(dest,target)
        raise
    receipt={'version':'0.2.0','installed_utc':stamp,'backup':str(backup),
             'pre_cleanup_save_backup':str(save_backup) if save_backup else None,'files':deployed,
             'protected':hashes,'profile_after':{p.name:sha(p) for p in after},
             'known_shelters_retired_on_load':42,'spawned_shelters_covered':True,
             'reported_bus':'fallout4.esm:0B4568','rebuilt_cells':9,'native_assets':len(build['assets']),
             'runtime_tested':False,'published':False}
    (HERE/'installation.json').write_text(json.dumps(receipt,indent=2))
    print('Installed global preservation-shelter removal and shoreline bus cleanup; runtime test pending.',flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--check-only',action='store_true')
    main(parser.parse_args().check_only)
