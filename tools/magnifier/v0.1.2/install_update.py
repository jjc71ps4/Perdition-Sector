"""Validate the compiled update and replace only its three changed files."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, os, shutil

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PACKAGE = HERE/'package'
DEST = ROOT/'mods/Perdition Magnifier Toggle - Test'
CHANGED = ['Scripts/PSMagnifierController.pex',
           'Scripts/Source/User/PSMagnifierController.psc', 'meta.ini']

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def atomic(path, data):
    temp = path.with_name(path.name+'.magnifier-update.tmp')
    temp.write_bytes(data)
    os.replace(temp, path)

def main():
    assert DEST.resolve().is_relative_to((ROOT/'mods').resolve())
    assert not (HERE/'installation.json').exists(), 'Update is already installed.'
    code = (HERE/'decompiled/PSMagnifierController.psc').read_text().lower()
    for token in ['togglekey = 119', 'refreshEquippedInstance', 'unequipnthitem',
                  'equipnthitem', 'getitembyhandle', 'updateinventoryitemdata']:
        assert token.lower() in code, token
    assert 'if !gardenofeden.unequipnthitem(' not in code
    assert 'if !gardenofeden.equipnthitem(' not in code
    assert 'getnthitemisequipped' in code
    for token in ['.DropNthItem(', '.AddItem(', '.RemoveItem(', '.EquipItem(',
                  '.SetEquippedWeaponLoadedAmmoCount(']:
        assert token.lower() not in code, token
    for p in PACKAGE.rglob('*'):
        if p.is_file() and p.relative_to(PACKAGE).as_posix() not in CHANGED:
            assert sha(p) == sha(DEST/p.relative_to(PACKAGE)), p
    profile = ROOT/'profiles/FO4ME'
    assert '+Perdition Magnifier Toggle - Test' in (profile/'modlist.txt').read_text()
    assert '*Perdition Magnifier Toggle.esp' in (profile/'plugins.txt').read_text()
    protected = list((profile/'saves').glob('*.fos'))+list((profile/'saves').glob('*.f4se'))
    protected += list(profile.glob('*.ini'))
    protected += [profile/p for p in ['modlist.txt','plugins.txt','loadorder.txt']]
    protected += list((ROOT/'overwrite/MCM/Settings').glob('*'))
    protected += [ROOT/'overwrite/Perdition Sector World.esp',
                  ROOT/'mods/Perdition Cambridge Vehicle Cleanup - Test/PSCambridgeCleanup.esp']
    protected = [p for p in protected if p.is_file()]
    hashes = {str(p):sha(p) for p in protected}
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%SZ')
    backup = HERE/'Backups'/stamp
    backup.mkdir(parents=True)
    for rel in CHANGED:
        target = backup/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(DEST/rel,target)
    validation = {'compile': 'passed', 'independent_decompilation':'passed',
                  'f8_virtual_key':119, 'exact_instance_reequip':True, 'native_results_are_diagnostic_only':True, 'actual_equipment_postcondition_checked':True,
                  'runtime_tested':False,
                  'unchanged_quest_seq_mcm':True,
                  'no_inventory_remove_readd_or_ammo_writes_in_bytecode':True}
    (HERE/'validation.json').write_text(json.dumps(validation,indent=2))
    try:
        for rel in CHANGED:
            atomic(DEST/rel,(PACKAGE/rel).read_bytes())
        for rel in CHANGED:
            assert sha(DEST/rel)==sha(PACKAGE/rel)
        assert all(sha(Path(p))==h for p,h in hashes.items()), 'Protected file changed during install.'
    except BaseException:
        for rel in CHANGED:
            atomic(DEST/rel,(backup/rel).read_bytes())
        raise
    receipt = {'version':'0.1.2','installed_utc':stamp,'backup':str(backup),
               'game_closed_verified_by_desktop_inventory':True,'runtime_tested':False,
               'files':{rel:sha(DEST/rel) for rel in CHANGED},
               'protected':hashes,'custom_binding_preserved':True}
    (HERE/'installation.json').write_text(json.dumps(receipt,indent=2))
    print(json.dumps({'installed':'0.1.2','changed':CHANGED,
                      'protected_files_verified':len(hashes),
                      'custom_binding_preserved':True,'runtime_tested':False}))

if __name__ == '__main__':
    main()
