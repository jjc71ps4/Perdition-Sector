"""Prepare source-only Git changes and verified binary transport manifests."""
from pathlib import Path
import hashlib,json,shutil
HERE=Path(__file__).resolve().parent;ROOT=Path(r'C:\Perdition Sector');PUBLIC=HERE/'Public'
SETUP=ROOT/'Development/Installer/v0.2.6-beta.1';PREFIX='release/recent-updates-2026.12.10/'

def sha(b):return hashlib.sha256(b).hexdigest()
def write(rel,text):
 p=PUBLIC/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text,encoding='utf-8',newline='\n')
def main():
 build=json.loads((HERE/'build_manifest.json').read_text())
 artifacts=[];local=[]
 for p in [*(HERE/a['filename'] for a in build['payload_archives']),SETUP/'Perdition_Sector_Installer_v0.2.6-beta.1_Beta.zip']:
  chunks=[];h=hashlib.sha256();offset=0
  with p.open('rb') as f:
   while data:=f.read(3*1024**2):
    chunks.append({'offset':offset,'bytes':len(data),'sha256':sha(data),'git_sha':hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()});h.update(data);offset+=len(data)
  row={'filename':p.name,'bytes':offset,'sha256':h.hexdigest(),'chunks':chunks}
  artifacts.append(row);local.append(dict(row,path=str(p)))
 for p in SETUP.rglob('*'):
  if not p.is_file() or p.suffix.lower() not in {'.py','.ps1','.psm1','.cs','.md','.json','.txt','.cmd'}:continue
  if p.name.endswith('.receipt.json') or p.name.startswith('Perdition_Sector_') or p.name.endswith('_results.json') or p.name=='test_results.json':continue
  if p.name in {'Streaming-Fixture.json','validation.json'}:continue
  write('installer/'+p.relative_to(SETUP).as_posix(),p.read_text(encoding='utf-8-sig'))
 transport={'tag':build['tag'],'title':'Perdition Sector - Cambridge cleanup, magnifier refinements and installer credits',
  'notes_file':PREFIX+'RELEASE_NOTES.md','channel_candidate':PREFIX+'beta-v2.candidate.json',
  'publication_receipt':PREFIX+'publication.json','readme_candidate':PREFIX+'README.next.md',
  'channel_readme_candidate':PREFIX+'CHANNEL_README.next.md','expected_channel_sha256':build['baseline_channel_sha256'],
  'retain_transport':True,'commit_message':'Publish Cambridge and magnifier updates with installer credits','artifacts':artifacts}
 write('release/revisions-0.2.3/transport.json',json.dumps(transport,indent=2)+'\n')
 (HERE/'transport_local.json').write_text(json.dumps(local,indent=2)+'\n')
 (HERE/'transport.json').write_text(json.dumps(transport,indent=2)+'\n')
 write(PREFIX+'prepare_publish.py',Path(__file__).read_text())
 for name in ['prepare_fixture.py','Test-Channel.ps1']:
  write(PREFIX+name,(HERE/name).read_text(encoding='utf-8-sig'))
 for name in ['channel_validation.json','credits_validation.json']:
  p=HERE/name
  if p.exists():write(PREFIX+name,p.read_text(encoding='utf-8-sig'))
 packets=[];packet=[];size=0;large=[]
 for p in sorted(PUBLIC.rglob('*')):
  if not p.is_file():continue
  rel=p.relative_to(PUBLIC).as_posix();b=p.read_bytes()
  assert p.suffix.lower() in {'.py','.psc','.cpp','.h','.asm','.ps1','.psm1','.cs','.md','.json','.txt','.cmd','.yml'}
  assert not any(t in rel.lower() for t in ['private','credentials','protected_hash','protected_metadata','installation.json','removed_files'])
  # Large text blobs are uploaded separately, retaining source-only tree entries.
  row={'path':rel,'mode':'100644','type':'blob'}
  if len(b)>450000:
   row['sha']=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
   large.append({'path':str(p),'relative':rel,'bytes':len(b),'git_sha':row['sha']})
  else:row['content']=b.decode('utf-8')
  length=len(json.dumps(row,ensure_ascii=False).encode('utf-8'))
  if packet and size+length>650000:packets.append(packet);packet=[];size=0
  packet.append(row);size+=length
 if packet:packets.append(packet)
 for i,packet in enumerate(packets):(HERE/f'tree_packet_{i}.json').write_text(json.dumps(packet,ensure_ascii=False),encoding='utf-8')
 (HERE/'large_text_blobs.json').write_text(json.dumps(large,indent=2)+'\n')
 summary={'source_files':sum(map(len,packets)),'tree_packets':len(packets),'large_text_blobs':large,
          'artifacts':[{k:v for k,v in r.items() if k!='chunks'} for r in artifacts],
          'binary_transport_chunks':sum(len(r['chunks']) for r in artifacts),'player_assets_in_git_tree':False}
 (HERE/'source_manifest.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
