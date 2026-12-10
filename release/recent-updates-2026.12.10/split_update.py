"""Keep each incremental package below the existing 500-MiB unpacked cap."""
from pathlib import Path
import hashlib,json,zipfile
HERE=Path(__file__).resolve().parent;PUBLIC=HERE/'Public';PREFIX='release/recent-updates-2026.12.10/'
def sha(b):return hashlib.sha256(b).hexdigest()
original=json.loads((HERE/'beta-v2.candidate.json').read_text())
baseline=json.loads((HERE/'beta-v2.baseline.json').read_text())
full=original['updates'][-1]
assert full['id']=='cambridge-magnifier-0.3.1'
groups=[[]];size=0
for row in full['files']:
 if size+row['bytes']>450*1024**2 and groups[-1]:groups.append([]);size=0
 groups[-1].append(row);size+=row['bytes']
assert len(groups)==2
updates=[];archives=[]
with zipfile.ZipFile(HERE/'Perdition_Cambridge_Magnifier_v0.3.1.zip') as source:
 for i,rows in enumerate(groups,1):
  name=f'Perdition_Cambridge_Magnifier_v0.3.1_Part{i}.zip';path=HERE/name
  with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as out:
   for row in rows:
    data=source.read(row['path']);assert sha(data)==row['sha256']
    info=zipfile.ZipInfo(row['path'],(2026,12,10,12,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16
    out.writestr(info,data)
  with zipfile.ZipFile(path) as check:
   assert len(check.infolist())==len(rows)
   assert sum(e.file_size for e in check.infolist())<=450*1024**2
   for row in rows:assert sha(check.read(row['path']))==row['sha256']
  u={k:v for k,v in full.items() if k not in {'id','name','files','url','bytes','sha256','profile_changes'}}
  u.update(id=full['id']+f'-part{i}',name=full['name']+f' ({i}/2)',files=rows,
           url=f'https://github.com/jjc71ps4/Perdition-Sector/releases/download/updates-2026.12.10.1/{name}',
           bytes=path.stat().st_size,sha256=sha(path.read_bytes()))
  if i==len(groups):u['profile_changes']=full['profile_changes']
  updates.append(u);archives.append({'filename':name,'id':u['id'],'bytes':path.stat().st_size,'unpacked_bytes':sum(r['bytes'] for r in rows),'sha256':u['sha256']})
candidate={**baseline,'updates':baseline['updates']+updates}
text=json.dumps(candidate,indent=2)+'\n'
(HERE/'beta-v2.candidate.json').write_text(text)
(PUBLIC/PREFIX/'beta-v2.candidate.json').write_text(text)
p=HERE/'build_manifest.json';b=json.loads(p.read_text());b['payload_archives']=archives;b['update_ids']=[u['id'] for u in updates];b['profile_enablement_after_all_parts']=True
p.write_text(json.dumps(b,indent=2)+'\n');(PUBLIC/PREFIX/'build_manifest.json').write_text(p.read_text())
(PUBLIC/PREFIX/'split_update.py').write_text(Path(__file__).read_text())
print(json.dumps({'split_updates':archives,'all_profile_activation_on_final_part':True}))
