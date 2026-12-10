"""Validate the quest and real attachment pairs, then install reversibly in MO2."""
from pathlib import Path
from datetime import datetime,timezone
import sys,json,hashlib,struct,shutil,os,subprocess
from build_toggle import ROOT,HERE,PACKAGE,PLUGIN,SCRIPT
sys.path.insert(0,str(ROOT/'Development/WorldCleanup/v0.1.0'))
from audit_build import inventory
from plugin_io import read_raw,canonical

MOD='Perdition Magnifier Toggle - Test'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def atomic(p,b):
    tmp=p.with_name(p.name+'.magnifier.tmp');tmp.write_bytes(b);os.replace(tmp,p)

def validate():
    _,order,paths=inventory();needed={'mk18.esp:001F8A','mk18_deluxe.esp:000043','huk_hk416.esp:00CE86','huk_hk416.esp:00D621'};winners={}
    for n in order:
        for r in read_raw(paths[n],{'OMOD'}):
            if r['key'] in needed:winners[r['key']]=r
    assert set(winners)==needed
    pairs=[]
    for a,b in [('mk18.esp:001F8A','mk18_deluxe.esp:000043'),('huk_hk416.esp:00CE86','huk_hk416.esp:00D621')]:
        ra,rb=winners[a],winners[b];da,db=ra['d'],rb['d']
        slot_a=canonical(struct.unpack_from('<I',da['DATA'],16)[0],ra['masters'],ra['plugin'])
        slot_b=canonical(struct.unpack_from('<I',db['DATA'],16)[0],rb['masters'],rb['plugin'])
        assert slot_a==slot_b,(a,b,slot_a,slot_b)
        assert da['DATA'][10:14]==db['DATA'][10:14]==b'WEAP'
        models=[d['MODL'].rstrip(b'\0').decode() for d in [da,db]];assert models[0]!=models[1]
        pairs.append({'raised':a,'folded':b,'attachment_point':slot_a,'models':models,'winners':[ra['plugin'],rb['plugin']]})
    rr=list(read_raw(PACKAGE/PLUGIN,{'QUST','WRLD','CELL','REFR','OMOD','WEAP'}));assert [r['sig'] for r in rr]==['TES4','QUST']
    quest=rr[1];assert quest['fid']==0x01000800
    assert (PACKAGE/'Seq/Perdition Magnifier Toggle.seq').read_bytes()==struct.pack('<I',quest['fid'])
    assert SCRIPT.encode() in quest['d']['VMAD'] and len(quest['d']['VMAD'])==8+len(SCRIPT)+3
    exe=ROOT/'Development/NewGame/v0.1.0/Tools/Champollion/Champollion.exe'
    subprocess.run([str(exe),str(PACKAGE/'Scripts'/(SCRIPT+'.pex')),'-p',str(HERE/'decompiled')],capture_output=True,check=True)
    decompiled=(HERE/'decompiled'/(SCRIPT+'.psc')).read_text()
    for token in ['RemoveModFromNthItem','AttachModToNthItem','GetItemByHandle','UpdateInventoryItemData','IsFiringWeapon']:assert token.lower() in decompiled.lower(),token
    for token in ['.DropNthItem(','.AddItem(','.RemoveItem(','.EquipItem(','.SetEquippedWeaponLoadedAmmoCount(']:assert token.lower() not in decompiled.lower(),token
    for p in PACKAGE.rglob('*.json'):json.loads(p.read_text())
    result={'status':'compiled and independently decompiled; runtime test pending','pairs':pairs,'quest_only_plugin':True,'instance_api_verified_in_bytecode':True,'runtime_tested':False,'files':{p.relative_to(PACKAGE).as_posix():{'sha256':sha(p),'bytes':p.stat().st_size} for p in PACKAGE.rglob('*') if p.is_file()}}
    (HERE/'validation.json').write_text(json.dumps(result,indent=2));print('Validated two attachment pairs, quest, SEQ, MCM, compiled native calls.')
    return result

def install():
    check=subprocess.run(['powershell','-NoProfile','-Command',"if (Get-Process Fallout4,ModOrganizer,CreationKit,FO4Edit -ErrorAction SilentlyContinue) { exit 1 }"],capture_output=True)
    assert check.returncode==0,'Close the game and editors before installing.'
    result=validate();dest=ROOT/'mods'/MOD;assert not dest.exists()
    profile=ROOT/'profiles/FO4ME';before={p: p.read_bytes() for p in [profile/n for n in ['modlist.txt','plugins.txt','loadorder.txt']]};after={}
    for p,data in before.items():
        assert PLUGIN.encode() not in data and MOD.encode() not in data
        nl=b'\r\n' if b'\r\n' in data else b'\n'
        if p.name=='modlist.txt':
            lines=data.splitlines(keepends=True);after[p]=lines[0]+b'+'+MOD.encode()+nl+b''.join(lines[1:])
        else:after[p]=data.rstrip(b'\r\n')+nl+(b'*' if p.name=='plugins.txt' else b'')+PLUGIN.encode()+nl
    protected=[ROOT/'overwrite/Perdition Sector World.esp']+list(profile.glob('*.ini'))+list((ROOT/'__MO_Saves').rglob('*.fos'))
    hashes={str(p):sha(p) for p in protected}
    stamp=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%SZ');backup=HERE/'Backups'/stamp;backup.mkdir(parents=True)
    for p,b in before.items():(backup/p.name).write_bytes(b)
    try:
        shutil.copytree(PACKAGE,dest)
        for p,b in after.items():assert p.read_bytes()==before[p];atomic(p,b)
        assert all(sha(p)==h for p,h in hashes.items())
        assert all(sha(dest/rel)==v['sha256'] for rel,v in result['files'].items())
    except BaseException:
        for p,b in before.items():atomic(p,b)
        if dest.exists():shutil.move(str(dest),str(backup/'IncompleteCandidate'))
        raise
    receipt={'installed_utc':stamp,'mod':MOD,'plugin':PLUGIN,'backup':str(backup),'runtime_tested':False,'protected':hashes,'files':result['files']}
    (HERE/'installation.json').write_text(json.dumps(receipt,indent=2));print('Installed and enabled magnifier test in FO4ME. F8 / wheel while aiming.')

if __name__=='__main__':{'validate':validate,'install':install}[sys.argv[1]]()
