"""Stage a Shoreline removal and optimization rebuild in an isolated CK tree."""
from pathlib import Path
from collections import defaultdict,Counter
from datetime import datetime
import hashlib,json,struct,sys,os,shutil
sys.path.insert(1,str(Path(__file__).resolve().parent.parent/'v0.1.0'))
from audit_build import ROOT,inventory
HERE=Path(__file__).resolve().parent
from plugin_io import read_raw,canonical,sub,record,group

sys.path.insert(0,str(ROOT/'Development/Performance/v0.3.0'))
from stage_concord import remap_record,mapper

BUILD=Path(r'C:\workspace\perdition-shoreline-build-20261204')
NAME='PSShorelineCleanup.esp'
VISNAME='PSShorelineVisBuild.esp'
MOD='Perdition Shoreline Vehicle Cleanup - Test'

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def main():
    assert not (BUILD/'stage.json').exists(),'Already staged'
    plan=json.loads((HERE/'shoreline_plan.json').read_text())
    folders,order,paths=inventory()
    assert order==plan['order'],'Profile changed; rerun the plan before staging.'
    assert all(sha(paths[n])==h for n,h in plan['source_hashes'].items())
    assert len(order)<254
    targets=set(plan['rebuild_cells']);remove={r['key'] for r in plan['selected']}
    cells={};refs={};bases={};world=None;block=None;original_cells={}
    for name in order:
        for r in read_raw(paths[name],{'CELL','REFR','WRLD','STAT','SCOL','LCRT'}):
            d=r['d'];k=r['key']
            if r['sig']=='CELL' and k in targets:
                cells[k]=r;original_cells[k]={'plugin':name,'fields_sha256':hashlib.sha256(r['blob']).hexdigest()}
            elif r['sig']=='REFR' and (r['cell'] in targets or k in refs):refs[k]=r
            elif r['sig'] in {'STAT','SCOL'}:
                swap=struct.unpack('<I',d['MODS'])[0] if len(d.get('MODS',b''))==4 else 0
                bases[k]={'raw_swap':swap,'masters':r['masters'],'plugin':name,'model':d.get('MODL',b'').rstrip(b'\0').decode()}
            elif r['sig']=='LCRT' and d.get('EDID',b'').rstrip(b'\0').lower() in {b'blockprevis',b'noprecombinereftype'}:block=k
            elif r['sig']=='WRLD' and k=='fallout4.esm:00003C':world=r
    assert set(cells)==targets and remove<=refs.keys() and world
    # Existing helper audits every form-bearing field for these record classes.
    def mapped(r,kind):
        return remap_record(r,mapper(r['masters'],r['plugin'],order),kind)
    def encode(r,updates=None,flags=None):
        ff=[(t,(updates or {}).get(t,v)) for t,v in r['fields']]
        existing={t for t,v in ff}
        ff += [(t,v) for t,v in (updates or {}).items() if t not in existing]
        return record(r['sig'],b''.join(sub(t,v) for t,v in ff),r['fid'],(r['flags']&~0x40000) if flags is None else flags&~0x40000,r['header'])
    build_refs=defaultdict(list);runtime_refs=defaultdict(list);variants=[];alpha=[];triggers={}
    for k,r in refs.items():
        if r['cell'] not in targets:continue
        if r['flags']&(0x20|0x800):continue
        d=r['d'];base=canonical(struct.unpack('<I',d['NAME'])[0],r['masters'],r['plugin']) if 'NAME' in d else None
        obj=bases.get(base);updates={}
        if obj and 'swap' not in obj:
            obj['swap']=canonical(obj['raw_swap'],obj['masters'],obj['plugin']) if obj['raw_swap'] else None
        selected=k in remove
        trigger_fields={'NAME','DATA','XSCL','XPRM','XALP','XLOD','XMSP','XLYR','XLRL','XLRT','XEZN','XLCN','XEMI','XOWN','XGLB','INAM','XLKR','XESP','XAPR','XIS2','XRDS','XLIG','XAPD','XRGD','XRGB','XWPG','XWCU','XCVL','XCVR','XHTW','XHLP','XHRT','XCLP','XMBR','XACT','XTRI','XTNM'}
        if not selected and not r['persistent'] and not r['flags']&0x400 and set(d)<=trigger_fields:triggers.setdefault(r['cell'],k)
        if obj and obj['swap'] and not any(d.get('XMSP',b'')):
            owner,local=obj['swap'].split(':');updates['XMSP']=struct.pack('<I',[n.lower() for n in order].index(owner)<<24|int(local,16));variants.append({'ref':k,'swap':obj['swap'],'model':obj['model']})
        if 'XALP' in d:
            assert block
            owner,local=block.split(':');updates['XLRT']=struct.pack('<I',[n.lower() for n in order].index(owner)<<24|int(local,16));alpha.append(k)
        if not(selected or updates):continue
        copy=mapped(r,'REFR')
        if selected:
            assert not r['persistent'] and not r['flags']&0x400
            today=datetime.now();stamp=((today.year-2000)<<9)|(today.month<<5)|today.day
            copy['header']=copy['header'][:16]+struct.pack('<HH',stamp,0)+copy['header'][20:]
            flags=copy['flags']|0x800
            runtime_refs[r['cell']].append((False,encode(copy,flags=flags)))
            build_refs[r['cell']].append((False,encode(copy,updates,flags)))
        else:build_refs[r['cell']].append((r['persistent'],encode(copy,updates)))
    assert set(triggers)==targets,('No suitable trigger',sorted(targets-set(triggers)))
    # Same winning CELL/WRLD data in both seeds; runtime omits build-only refs.
    def make_seed(refsets,description,trigger=True):
        cellbytes=[]
        for k,r in cells.items():
            c=mapped(r,'CELL');children=list(refsets[k])
            if trigger and triggers[k] not in {x['key'] for x in plan['selected']}:
                rr=refs[triggers[k]]
                # If the chosen trigger already has a build material override,
                # avoid a second record for that ID.
                triggerfid=mapper(rr['masters'],rr['plugin'],order)(rr['fid'])
                if not any(struct.unpack_from('<I',b,12)[0]==triggerfid for _,b in children):children.append((False,encode(mapped(rr,'REFR'))))
            persistent=b''.join(b for p,b in children if p);temporary=b''.join(b for p,b in children if not p)
            subgroups=(group(c['fid'],8,persistent) if persistent else b'')+(group(c['fid'],9,temporary) if temporary else b'')
            cellbytes.append(encode(c)+(group(c['fid'],6,subgroups) if subgroups else b''))
        wrld=mapped(world,'WRLD')
        # Exterior cells must retain their vanilla block/subblock hierarchy.
        byblock=defaultdict(lambda:defaultdict(list))
        for k,cbytes in zip(cells,cellbytes):
            x,y=plan['rebuild_cells'][k]['grid']
            byblock[(x//32,y//32)][(x//8,y//8)].append(cbytes)
        blocks=[]
        for (bx,by),subs in sorted(byblock.items()):
            blockbody=b''.join(group(struct.pack('<hh',sy,sx),5,b''.join(vals)) for (sx,sy),vals in sorted(subs.items()))
            blocks.append(group(struct.pack('<hh',by,bx),4,blockbody))
        body=group(b'WRLD',0,encode(wrld)+group(wrld['fid'],1,b''.join(blocks)))
        count=1+len(cells)+sum(len(v) for v in refsets.values())+(len(cells) if trigger else 0)
        head=sub('HEDR',struct.pack('<fII',1.0,count,0x800))+sub('CNAM',b'Perdition Sector\0')+sub('SNAM',description.encode()+b'\0')
        for n in order:head+=sub('MAST',n.encode()+b'\0')+sub('DATA',b'\0'*8)
        return record('TES4',head)+body
    seed=make_seed(build_refs,'Shoreline static vehicle cleanup and native optimization seed')
    runtime=make_seed(runtime_refs,'Shoreline static vehicle cleanup; native optimization pending',False)
    (BUILD/'Data').mkdir(parents=True,exist_ok=True)
    previous=Path(r'C:\workspace\perdition-cambridge-build-20261204')
    for p in previous.iterdir():
        if p.is_file() and (p.suffix.lower() in {'.dll','.database','.pak'} or p.name in {'CreationKit.exe','CreationKit.ini','CreationKitCustom.ini','CreationKitPrefs.ini','CreationKitPlatformExtended.ini','CreationKitPlatformExtendedMessagesBlacklist.txt','steam_appid.txt','Fallout4_Default.ini'}):shutil.copy2(p,BUILD/p.name)
    # Archives are immutable inputs; only these use hardlinks. Every loose file
    # and plugin is copied, so native output can never mutate the live source.
    providers={}
    for mod,folder in folders+[('game',Path(r'C:\_Fallout 4\Data'))]:
        for root,dirs,files in os.walk(folder):
            for n in files:
                p=Path(root)/n;rel=p.relative_to(folder).as_posix().lower()
                if ('/' not in rel and p.suffix.lower() in {'.ba2','.csg','.cdx'}) or rel.split('/')[0] in {'meshes','materials','vis'}:providers.setdefault(rel,p)
    # Refuse to exhaust the workspace before starting a copied-input build.
    needed=sum(p.stat().st_size for rel,p in providers.items() if not (p.suffix.lower()=='.ba2' and any(t in p.name.lower() for t in ['textures','voices','sounds','animations','startup','nvflex'])))
    free=shutil.disk_usage(BUILD).free
    assert free>needed+2*1024**3,('Insufficient staging space',free,needed)
    print('Staging immutable archive/loose inputs:',needed,'bytes; free:',free,flush=True)
    copied=0;linked=0
    for n,p in paths.items():shutil.copy2(p,BUILD/'Data'/n)
    for rel,p in providers.items():
        ext=p.suffix.lower()
        if ext=='.ba2' and any(s in p.name.lower() for s in ['textures','voices','sounds','animations','startup','nvflex']):continue
        # Precombined loose inputs are copied only when not target cells.
        if rel.startswith('meshes/precombined/') and any(Path(rel).name.lower().startswith(k.split(':')[1].lower().zfill(8)+'_') for k in targets):continue
        dest=BUILD/'Data'/rel;dest.parent.mkdir(parents=True,exist_ok=True)
        if ext=='.ba2':
            try:os.link(p,dest);linked+=1
            except OSError:
                shutil.copy2(p,dest);copied+=1
                if copied%10==0:print('Archive/loose inputs copied:',copied,flush=True)
        else:shutil.copy2(p,dest);copied+=1
    (BUILD/'Data'/NAME).write_bytes(seed);(BUILD/'source-seed.esp').write_bytes(seed);(BUILD/'runtime-seed.esp').write_bytes(runtime)
    for i,n in enumerate(order+[NAME]):os.utime(BUILD/'Data'/n,(1700000000+10*i,1700000000+10*i))
    manifest={'plugin':NAME,'mod':MOD,'order':order,'paths':{n:str(p) for n,p in paths.items()},'source_hashes':plan['source_hashes'],'targets':[int(k.split(':')[1],16) for k in targets],'centers':[int(k.split(':')[1],16) for k in plan['visibility_centers']],'removed':sorted(remove),'material_variants':variants,'alpha_exclusions':alpha,'original_cells':original_cells,'seed_sha256':sha(BUILD/'Data'/NAME),'copied':copied,'linked_archives':linked}
    (BUILD/'stage.json').write_text(json.dumps(manifest,indent=2));(HERE/'build_location.txt').write_text(str(BUILD))
    print(json.dumps({k:v for k,v in manifest.items() if k in {'plugin','copied','linked_archives'}}));print('Cells',len(cells),'removals',len(remove),'material variants',len(variants),'alpha exclusions',len(alpha),flush=True)

if __name__=='__main__':main()
