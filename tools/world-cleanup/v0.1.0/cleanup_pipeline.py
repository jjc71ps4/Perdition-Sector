"""Merge only verified native optimization output into the removal patch."""
from stage_cleanup import *
sys.path.insert(0,str(ROOT/'Development/Performance/v0.2.0'))
from merge_lexington import replace_fields,transform_tree,reset_count,mapped_field
sys.path.insert(0,str(ROOT/'Development/Performance/v0.1.1'))
from build_visibility_test import records,encoded,walk_count

PACKAGE=HERE/'package'/MOD
OPTFIELDS={'PCMB','XCRI','VISI','RVIS','XPRI'}

def masters(data):return [v.rstrip(b'\0').decode() for t,v in next(records(data))['fields'] if t=='MAST']

def check_log():
    log=(BUILD/'CKBuild.log').read_text(errors='replace')
    errors=[s for s in log.splitlines() if any(t in s.lower() for t in ['visibility task did not complete','out of handle array','out of memory','failed to generate','fatal error','failed to save'])]
    assert not errors,errors[:10]
    return errors

def merge():
    stage=json.loads((BUILD/'stage.json').read_text());path=BUILD/'Data'/NAME;seed=path.read_bytes();assert sha(path)==stage['seed_sha256']
    native=(BUILD/'Data/CombinedObjects.esp').read_bytes();remap=mapper(masters(native),'CombinedObjects.esp',stage['order'])
    cells={r['fid']:r for r in records(seed) if r['sig']=='CELL'}
    generated={remap(r['fid']):r for r in records(native) if r['sig']=='CELL'}
    assert set(cells)==set(generated)==set(stage['targets'])
    excluded=set(stage['removed'])|set(stage['alpha_exclusions']);replacements={};details=[];combined=set();without_physics=[];archives=None
    for fid,c in cells.items():
        g=generated[fid];d=dict(g['fields']);updates={t:mapped_field(t,d[t],remap) for t in ['PCMB','XCRI']}
        x=updates['XCRI'];n,count=struct.unpack_from('<II',x);assert len(x)==8+4*n+4*count and count%2==0
        refs={canonical(f,stage['order'],NAME) for f,m in struct.iter_unpack('<II',x[8+4*n:])}
        assert not refs&excluded,('Excluded geometry combined',hex(fid),refs&excluded)
        combined|=refs
        for mesh, in struct.iter_unpack('<I',x[8:8+4*n]):assert (BUILD/f'Data/meshes/precombined/{fid:08X}_{mesh:08X}_OC.NIF').is_file()
        physics=BUILD/f'Data/meshes/precombined/{fid:08X}_Physics.NIF'
        if not physics.is_file():
            # A foliage-only cell legitimately has no combined collision. Prove
            # that its reference membership is unchanged and no old collision
            # asset could remain visible through the runtime providers.
            from asset_io import BA2
            from audit_build import inventory
            old=dict(c['fields'])['XCRI'];oldn=struct.unpack_from('<I',old)[0]
            oldrefs={canonical(f,stage['order'],NAME) for f,m in struct.iter_unpack('<II',old[8+4*oldn:])}
            assert oldrefs==refs and refs,('Missing generated collision',hex(fid))
            rel=f'meshes/precombined/{fid:08X}_Physics.NIF'
            assert not any((folder/rel).exists() for _,folder in inventory()[0])
            if archives is None:archives=[BA2(p) for p in (BUILD/'Data').glob('*.ba2')]
            assert not any(rel.lower() in archive.entries for archive in archives),('Old collision asset would remain',hex(fid))
            without_physics.append(fid)
        replacements[fid]=replace_fields(c,updates,g['header'][16:20]);details.append({'cell':f'{fid:08X}','meshes':n,'combined_refs':count//2})
    check_log();merged=reset_count(transform_tree(seed,replacements,True));path.write_bytes(merged)
    stage['cells_without_collision']=without_physics;(BUILD/'stage.json').write_text(json.dumps(stage,indent=2))
    # Use the geometry seed as a master; trigger each visibility cluster once.
    triggers={}
    rr=list(records(merged));centers=set(stage['centers'])
    for r in read_raw(path,{'REFR'}):
        if r['sig']=='REFR' and r['cell'] and int(r['cell'].split(':')[1],16) in centers and not r['flags']&(0x20|0x800|0x400):triggers.setdefault(int(r['cell'].split(':')[1],16),r)
    assert set(triggers)==centers
    keep={}
    for r in rr:
        if r['sig']=='CELL' and r['fid'] in centers:
            t=triggers[r['fid']]
            keep[r['fid']]=encoded(r)+group(r['fid'],6,group(r['fid'],9,record('REFR',t['blob'],t['fid'],t['flags']&~0x40000,t['header'])))
    def filter_tree(start,end):
        out=[]
        while start<end:
            h=merged[start:start+24];sig,size,flags,fid=struct.unpack_from('<4sIII',h)
            if sig==b'GRUP':
                if struct.unpack_from('<i',h,12)[0]==6:start+=size;continue
                children=filter_tree(start+24,start+size)
                if children:out.append(h[:4]+struct.pack('<I',24+len(children))+h[8:]+children)
                start+=size;continue
            if sig==b'WRLD':out.append(merged[start:start+24+size])
            elif sig==b'CELL' and fid in keep:out.append(keep[fid])
            start+=24+size
        return b''.join(out)
    body=filter_tree(0,len(merged));head=sub('HEDR',struct.pack('<fII',1.0,walk_count(body),0x800))+sub('CNAM',b'Perdition Sector\0')
    for n in stage['order']+[NAME]:head+=sub('MAST',n.encode()+b'\0')+sub('DATA',b'\0'*8)
    visseed=record('TES4',head)+body
    (BUILD/'Data'/VISNAME).write_bytes(visseed)
    for i,n in enumerate(stage['order']+[NAME,VISNAME]):os.utime(BUILD/'Data'/n,(1700000000+10*i,1700000000+10*i))
    shutil.copy2(BUILD/'CKBuild.log',BUILD/'precombine-build.log')
    result={'cells':details,'removed_references_excluded':len(stage['removed']),'combined_references':len(combined)}
    (BUILD/'precombine-validation.json').write_text(json.dumps(result,indent=2));print('Precombines verified',len(cells),'cells;',len(stage['removed']),'removals excluded.')

def materials():
    import importlib.util
    spec=importlib.util.spec_from_file_location('cambridge_material_audit',HERE/'validate_materials.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.main()

def finish():
    sys.path.insert(0,str(ROOT/'Development/ModelWorkbench/MK18/v0.1.0'))
    from asset_io import nif_header
    stage=json.loads((BUILD/'stage.json').read_text());seed=(BUILD/'runtime-seed.esp').read_bytes();geometry=(BUILD/'Data'/NAME).read_bytes();native=(BUILD/'Data/PreVis.esp').read_bytes()
    remap=mapper(masters(native),'PreVis.esp',stage['order']);cells={r['fid']:r for r in records(seed) if r['sig']=='CELL'}
    geom={r['fid']:r for r in records(geometry) if r['sig']=='CELL'};generated={remap(r['fid']):r for r in records(native) if r['sig']=='CELL'}
    assert set(cells)==set(geom)==set(generated)==set(stage['targets'])
    material_summary=json.loads((BUILD/'material-validation.json').read_text())['summary']
    assert material_summary['all_variants_verified'] and material_summary['references']==len(stage['material_variants'])
    excluded=set(stage['removed'])|set(stage['alpha_exclusions']);replacements={};assets={};details=[];allrefs=set();allxpri=set()
    for fid,c in cells.items():
        g=dict(generated[fid]['fields']);gd=dict(geom[fid]['fields'])
        updates={t:gd[t] for t in ['PCMB','XCRI']};updates.update({t:mapped_field(t,g[t],remap) for t in ['VISI','RVIS','XPRI'] if t in g});updates.setdefault('XPRI',b'')
        assert updates['PCMB']==updates['VISI'],hex(fid)
        changed=replace_fields(c,updates,geom[fid]['header'][16:20]);replacements[fid]=changed
        d=dict(next(records(changed))['fields']);old=dict(c['fields'])
        assert [(t,v) for t,v in next(records(changed))['fields'] if t not in OPTFIELDS]==[(t,v) for t,v in c['fields'] if t not in OPTFIELDS]
        center=struct.unpack('<I',d['RVIS'])[0];assert center in stage['centers']
        rel=f'vis/fallout4.esm/{center:08X}.uvd';p=BUILD/'Data'/rel;uvd=p.read_bytes();assert len(uvd)>10000 and struct.unpack_from('<I',uvd,8)[0]==len(uvd);assets[rel]=p
        x=d['XCRI'];n,count=struct.unpack_from('<II',x)
        allrefs|={canonical(f,stage['order'],NAME) for f,m in struct.iter_unpack('<II',x[8+4*n:])};allxpri|={canonical(f,stage['order'],NAME) for f, in struct.iter_unpack('<I',d['XPRI'])}
        for mesh, in struct.iter_unpack('<I',x[8:8+4*n]):
            rel=f'meshes/precombined/{fid:08X}_{mesh:08X}_OC.NIF';assets[rel]=BUILD/'Data'/rel
        rel=f'meshes/precombined/{fid:08X}_Physics.NIF'
        if fid not in stage['cells_without_collision']:assets[rel]=BUILD/'Data'/rel
        details.append({'cell':f'{fid:08X}','meshes':n,'combined_refs':count//2,'center':f'{center:08X}'})
    assert not (allrefs|allxpri)&excluded,('Removed or alpha-sensitive object remains in optimization',(allrefs|allxpri)&excluded)
    check_log();final=reset_count(transform_tree(seed,replacements,True))
    before={r['fid']:r['blob'] for r in records(seed) if r['sig']=='REFR'};after={r['fid']:r['blob'] for r in records(final) if r['sig']=='REFR'};assert before==after
    rr=[r for r in records(final) if r['sig']=='REFR'];assert len(rr)==len(stage['removed']) and all(r['flags']&0x800 and not r['flags']&0x20 for r in rr)
    for rel,p in assets.items():
        assert p.is_file()
        if p.suffix.lower()=='.nif':
            n=nif_header(p.read_bytes());footer=n['footer'];count=struct.unpack_from('<I',footer)[0];assert len(footer)==4+4*count and all(-1<=v<len(n['blocks']) for v, in struct.iter_unpack('<i',footer[4:]))
    PACKAGE.mkdir(parents=True,exist_ok=True);(PACKAGE/NAME).write_bytes(final)
    for rel,p in assets.items():
        dest=PACKAGE/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
    (PACKAGE/'meta.ini').write_text('[General]\nversion=0.1.0\nnotes=Cambridge static vehicle cleanup with native precombine, collision and visibility rebuild.\n')
    result={'plugin':NAME,'mod':MOD,'plugin_sha256':sha(PACKAGE/NAME),'source_hashes':stage['source_hashes'],'cells':details,'removed_references':stage['removed'],'assets':{rel:{'bytes':p.stat().st_size,'sha256':sha(p)} for rel,p in assets.items()},'material_validation':json.loads((BUILD/'material-validation.json').read_text())['summary'],'runtime_tested':False,'kb47_dynamic_bases_preserved':True,'static_vehicle_policy':'remove selected static references, including those with KB47 loose replacement models','disabled_not_deleted':True}
    (HERE/'build_manifest.json').write_text(json.dumps(result,indent=2));shutil.copy2(BUILD/'CKBuild.log',BUILD/'previs-build.log');print('Validated candidate',len(cells),'cells;',len(rr),'static removals;',len(assets),'native assets.')

if __name__=='__main__':{'merge':merge,'materials':materials,'finish':finish}[sys.argv[1]]()
