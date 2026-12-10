from pathlib import Path
import hashlib,json,shutil
ROOT=Path(r'C:\Perdition Sector');HERE=Path(__file__).resolve().parent
FIXTURE=Path(r'C:\workspace\Perdition_Recent_Update_Fixture_20261210')
assert not FIXTURE.exists(),'Fixture already exists'
update=json.loads((HERE/'beta-v2.candidate.json').read_text())['updates'][-1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for row in update['files']:
 p=ROOT/row['path'];assert sha(p)==row['sha256'];q=FIXTURE/row['path'];q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
profile=FIXTURE/'profiles/FO4ME';profile.mkdir(parents=True)
mods=set(update['profile_changes']['enable_mods']);plugins=set(update['profile_changes']['enable_plugins'])
for name in ['modlist.txt','plugins.txt','loadorder.txt']:
 lines=(ROOT/'profiles/FO4ME'/name).read_text(encoding='utf-8-sig').splitlines()
 lines=[s for s in lines if (s[1:] if name=='modlist.txt' else s.lstrip('*')) not in (mods if name=='modlist.txt' else plugins)]
 (profile/name).write_text('\n'.join(lines)+'\n',encoding='utf-8')
shutil.copy2(ROOT/'profiles/FO4ME/fallout4prefs.ini',profile/'fallout4prefs.ini')
(profile/'saves').mkdir();(profile/'saves/keep.fos').write_bytes(b'personal save fixture')
(FIXTURE/'overwrite/MCM/Settings').mkdir(parents=True);(FIXTURE/'overwrite/MCM/Settings/PSMagnifier.ini').write_text('[General]\nbF8=0\n')
(FIXTURE/'ModOrganizer.exe').write_bytes(b'non-executable installer fixture')
shutil.copy2(ROOT/'overwrite/Perdition Sector World.esp',FIXTURE/'overwrite/Perdition Sector World.esp')
# Exercise a real old-ESP replacement, using a verified published predecessor.
menu=json.loads((ROOT/'Development/ModelWorkbench/MK18/OpticMenuCleanup/v0.1.0/installation.json').read_text())
rel='mods/M249/m249.esp';old=Path(menu['backup'])/rel;row=next(x for x in update['files'] if x['path']==rel)
assert sha(old)==row['previous_sha256'];shutil.copy2(old,FIXTURE/rel)
missing='mods/Perdition Preservation Shelter Removal - Test/Seq/PSPreservationRemoval.seq'
assert (FIXTURE/missing).resolve().is_relative_to(FIXTURE.resolve());(FIXTURE/missing).unlink()
(HERE/'fixture.json').write_text(json.dumps({'root':str(FIXTURE),'real_old_esp_replaced':rel,'new_file_missing':missing,'files':len(update['files'])},indent=2))
print('Fixture prepared with a verified old ESP, missing new quest sequence, custom keybind and save.')
