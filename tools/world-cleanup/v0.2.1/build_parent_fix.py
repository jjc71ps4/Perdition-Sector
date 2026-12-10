"""Detach exactly two Pulowski doors; preserve their shared parent and CELL data."""
from pathlib import Path
import hashlib,json,struct,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PACKAGE=HERE/'package/Perdition Preservation Shelter Removal - Test'
NAME='PSShelterParentFix.esp'
TARGETS={'fallout4.esm:2392F8','fallout4.esm:2392F9'}
PARENT='fallout4.esm:187965'
sys.path.insert(1,str(HERE.parent/'v0.1.0'))
from audit_build import inventory
from plugin_io import read_raw,canonical,sub,record,group
sys.path.insert(1,str(ROOT/'Development/Performance/v0.3.0'))
from stage_concord import remap_record,mapper

def encode(r):
    return record(r['sig'],b''.join(sub(t,v) for t,v in r['fields']),r['fid'],r['flags']&~0x40000,r['header'])

def main():
    _,order,paths=inventory()
    # The fix contains no quest forms and needs no dependency on its helper ESP.
    masters=[n for n in order if n.lower()!='pspreservationremoval.esp']
    assert len(masters)<254 and NAME.lower() not in [n.lower() for n in order]
    refs={};cell=None;world=None;parent=None
    for name in order:
        for r in read_raw(paths[name],{'REFR','CELL','WRLD'}):
            if r['key'] in TARGETS:refs[r['key']]=r
            if r['key']=='fallout4.esm:00E427':cell=r
            if r['key']=='fallout4.esm:00003C':world=r
            if r['key']==PARENT:parent=r
    assert set(refs)==TARGETS and cell and world and parent
    bodies=[];details=[]
    for key in sorted(TARGETS):
        r=refs[key];d=r['d'];mapping=mapper(r['masters'],r['plugin'],masters)
        assert r['cell']==cell['key'] and not r['flags']&(0x20|0x400)
        assert canonical(struct.unpack('<I',d['NAME'])[0],r['masters'],r['plugin'])=='fallout4.esm:04AA97'
        assert canonical(struct.unpack_from('<I',d['XESP'])[0],r['masters'],r['plugin'])==PARENT
        ff=[]
        for tag,data in r['fields']:
            assert tag in {'NAME','XACT','XLYR','ONAM','DATA','XESP'},(key,tag)
            if tag=='XESP':continue
            if tag in {'NAME','XLYR'}:data=struct.pack('<I',mapping(struct.unpack('<I',data)[0]))
            if tag=='ONAM':assert data==b''
            ff.append((tag,data))
        copy=dict(r,fields=ff,fid=mapping(r['fid']),flags=r['flags']|0x800)
        bodies.append(encode(copy))
        details.append({'ref':key,'cell':r['cell'],'old_parent':PARENT,'source':r['plugin'],
                        'source_blob_sha256':hashlib.sha256(r['blob']).hexdigest()})
    mapped_cell=remap_record(cell,mapper(cell['masters'],cell['plugin'],masters),'CELL')
    mapped_world=remap_record(world,mapper(world['masters'],world['plugin'],masters),'WRLD')
    # The selected master order preserves these existing wire IDs as well as
    # their canonical identities. No CELL or WRLD field changes are permitted.
    assert mapped_cell['blob']==cell['blob']
    assert mapped_world['blob']==world['blob']
    data=dict(mapped_cell['fields']);x,y=struct.unpack('<ii',data['XCLC'][:8])
    children=group(mapped_cell['fid'],9,b''.join(bodies))
    cellbody=encode(mapped_cell)+group(mapped_cell['fid'],6,children)
    blocks=group(struct.pack('<hh',y//32,x//32),4,group(struct.pack('<hh',y//8,x//8),5,cellbody))
    body=group(b'WRLD',0,encode(mapped_world)+group(mapped_world['fid'],1,blocks))
    head=sub('HEDR',struct.pack('<fII',1.0,4,0x800))+sub('CNAM',b'Perdition Sector\0')+sub('SNAM',b'Detach only Cambridge Pulowski shelters from their shared enable parent\0')
    for name in masters:head+=sub('MAST',name.encode()+b'\0')+sub('DATA',b'\0'*8)
    PACKAGE.mkdir(parents=True,exist_ok=True)
    (PACKAGE/NAME).write_bytes(record('TES4',head)+body)
    result={'version':'0.2.1','plugin':NAME,'refs':details,'parent_not_overridden':PARENT,
            'cell':cell['key'],'cell_blob_sha256':hashlib.sha256(cell['blob']).hexdigest(),
            'world_blob_sha256':hashlib.sha256(world['blob']).hexdigest(),
            'cell_world_data_unchanged':True,'optimization_and_assets_unchanged':True,
            'source_hashes':{name:hashlib.sha256(paths[name].read_bytes()).hexdigest() for name in order},
            'source_paths':{name:str(p) for name,p in paths.items()},
            'plugin_sha256':hashlib.sha256((PACKAGE/NAME).read_bytes()).hexdigest(),'runtime_tested':False}
    (HERE/'parent_fix_manifest.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({'parent_fix_built':True,'target_refs':2,'shared_parent_changed':False,'cell_world_data_unchanged':True}))

if __name__=='__main__':main()
