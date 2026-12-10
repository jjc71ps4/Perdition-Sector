"""Install the validated zoom bridge as a separate, reversible MO2 override."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,shutil

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PACKAGE=HERE/'package'
DEST=ROOT/'mods/Perdition Magnifier Toggle - Test'
CHANGED=['Scripts/PSMagnifierController.pex','Scripts/Source/User/PSMagnifierController.psc',
         'meta.ini']

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def atomic(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_name(p.name+'.magnifier-update.tmp');tmp.write_bytes(data);os.replace(tmp,p)

def main():
    assert not (HERE/'installation.json').exists(),'Already installed'
    assert DEST.resolve().is_relative_to((ROOT/'mods').resolve())
    native=json.loads((HERE/'native_manifest.json').read_text())
    checks=json.loads((HERE/'native_validation.json').read_text())
    assert checks['passed'] and checks['native_machine_code_tests']==6
    assert sha(Path(native['baseline']))==native['baseline_sha256']
    assert sha(PACKAGE/'F4SE/Plugins/SideAimAni.dll')==native['sha256']
    code=(HERE/'decompiled/PSMagnifierController.psc').read_text().lower()
    for token in ['togglekey = 119','authoredopticzoom','return 4.5',
                  'sideaim:sideaim.changezoomdata(request)','getnthitemisequipped',
                  'getitembyhandle','unequipnthitem','equipnthitem']:
        assert token in code,token
    for token in ['.dropnthitem(','.additem(','.removeitem(','.equipitem(',
                  '.setequippedweaponloadedammocount(','setgamesettingfloat','setini']:
        assert token not in code,token
    assert 'getpropertymodifiers' not in code
    zoom_sources=json.loads((HERE/'optic_zoom_sources.json').read_text())
    for entry in zoom_sources['values']:
        assert sha(Path(entry['winning_path']))==entry['sha256']
        assert entry['fov_multiplier']>0
    assert sha(PACKAGE/'F4SE/Plugins/SideAimAni.dll')==sha(DEST/'F4SE/Plugins/SideAimAni.dll')
    # The already confirmed equipment-restoration function is unchanged.
    current=(ROOT/'Development/MagnifierToggle/v0.1.2/package/Scripts/Source/User/PSMagnifierController.psc').read_text()
    candidate=(PACKAGE/'Scripts/Source/User/PSMagnifierController.psc').read_text()
    def body(text,name):
        start=text.index('bool Function '+name+'(')
        return text[start:text.index('EndFunction',start)+len('EndFunction')]
    for name in ['RefreshEquippedInstance','HasOtherEquippedWeapon']:
        assert body(current,name)==body(candidate,name),name
    for p in PACKAGE.rglob('*'):
        if p.is_file() and p.relative_to(PACKAGE).as_posix() not in CHANGED:
            assert sha(p)==sha(DEST/p.relative_to(PACKAGE)),p
    profile=ROOT/'profiles/FO4ME'
    enabled=[s[1:] for s in (profile/'modlist.txt').read_text(encoding='utf-8-sig').splitlines() if s.startswith('+')]
    assert enabled.index(DEST.name)<enabled.index('Perdition New Game - Test')
    protected=list((profile/'saves').glob('*.fos'))+list((profile/'saves').glob('*.f4se'))
    protected+=list(profile.glob('*.ini'))+[profile/n for n in ['modlist.txt','plugins.txt','loadorder.txt']]
    protected+=list((ROOT/'overwrite/MCM/Settings').glob('*'))
    protected+=[Path(native['baseline']),ROOT/'mods/Perdition New Game - Test/F4SE/Plugins/mcm.dll',
                ROOT/'mods/Side Aim Framework/F4SE/Plugins/SideAimAni.dll',
                ROOT/'overwrite/Perdition Sector World.esp',
                ROOT/'mods/Perdition Cambridge Vehicle Cleanup - Test/PSCambridgeCleanup.esp']
    protected=[p for p in protected if p.is_file()]
    hashes={str(p):sha(p) for p in protected}
    stamp=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%SZ')
    backup=HERE/'Backups'/stamp;backup.mkdir(parents=True)
    originals={}
    for rel in CHANGED:
        p=DEST/rel;originals[rel]=p.read_bytes() if p.is_file() else None
        if originals[rel] is not None:
            target=backup/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(originals[rel])
    (backup/'previous_file_presence.json').write_text(json.dumps({p:b is not None for p,b in originals.items()},indent=2))
    try:
        for rel in CHANGED:atomic(DEST/rel,(PACKAGE/rel).read_bytes())
        assert all(sha(DEST/rel)==sha(PACKAGE/rel) for rel in CHANGED)
        assert all(sha(Path(p))==h for p,h in hashes.items()),'Protected file changed during install'
    except BaseException:
        for rel,b in originals.items():
            p=DEST/rel
            if b is not None:atomic(p,b)
            elif p.is_file():
                assert p.resolve().is_relative_to(DEST.resolve());p.unlink()
        raise
    receipt={'version':'0.1.4','installed_utc':stamp,'backup':str(backup),
             'game_closed_verified_by_desktop_inventory':True,'runtime_tested':False,
             'files':{p:sha(DEST/p) for p in CHANGED},'protected':hashes,
             'custom_binding_preserved':True,'working_restoration_function_unchanged':True,
             'native_checks':checks,'native_bridge_unchanged':True,'optic_zoom_sources':zoom_sources}
    (HERE/'installation.json').write_text(json.dumps(receipt,indent=2))
    print(json.dumps({'installed':'0.1.4','changed_files':len(CHANGED),
                      'protected_files_verified':len(hashes),'native_tests_passed':True,
                      'runtime_tested':False}))

if __name__=='__main__':main()
