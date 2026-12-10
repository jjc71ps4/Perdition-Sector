"""Read the effective MO2 build; audit vehicle bases and Cambridge references."""
from pathlib import Path
from collections import Counter
import json, re, struct, sys, hashlib

ROOT = Path(r'C:\Perdition Sector')
HERE = Path(__file__).resolve().parent
GAME = Path(r'C:\_Fallout 4\Data')
sys.path.insert(0, str(ROOT / 'Development/ModelWorkbench/MK18/v0.1.0'))
from asset_io import plugin_records
from plugin_io import read_raw, canonical

def read_records(path,wanted):
    """Compact audit metadata using the project's own streaming parser."""
    for r in read_raw(path,wanted):
        d=r['d'];row={k:r[k] for k in ['sig','key','flags','cell','world']}
        row['edid']=d.get('EDID',b'').rstrip(b'\0').decode(errors='replace')
        if r['sig']=='CELL':
            row['grid']=list(struct.unpack_from('<ii',d['XCLC'])) if 'XCLC' in d else None
            row['previs']={t:d[t].hex() for t in ['PCMB','VISI'] if t in d}
            if 'RVIS' in d:row['previs']['RVIS']=canonical(struct.unpack('<I',d['RVIS'])[0],r['masters'],r['plugin'])
            row['xcri']=[];row['combined_meshes']=0
            if 'XCRI' in d:
                x=d['XCRI'];n,count=struct.unpack_from('<II',x);assert len(x)==8+4*n+4*count and count%2==0
                row['combined_meshes']=n;row['xcri']=[(canonical(f,r['masters'],r['plugin']),m) for f,m in struct.iter_unpack('<II',x[8+4*n:])]
            row['xpri']=[canonical(f,r['masters'],r['plugin']) for f, in struct.iter_unpack('<I',d.get('XPRI',b''))]
        elif r['sig']=='REFR':
            row['deleted']=bool(r['flags']&0x20);row['initially_disabled']=bool(r['flags']&0x800)
            row['base']=canonical(struct.unpack('<I',d['NAME'])[0],r['masters'],r['plugin']) if 'NAME' in d else None
        yield row

def inventory():
    profile = ROOT / 'profiles/FO4ME'
    enabled = [x[1:] for x in (profile/'modlist.txt').read_text(encoding='utf-8-sig').splitlines() if x.startswith('+')]
    folders = [('overwrite', ROOT/'overwrite')] + [(x, ROOT/'mods'/x) for x in enabled]
    providers = {}
    for mod, folder in folders:
        for p in folder.iterdir():
            if p.is_file() and p.suffix.lower() in {'.esm','.esl','.esp'}:
                providers.setdefault(p.name.lower(), (mod, p))
    active = [x[1:] for x in (profile/'plugins.txt').read_text(encoding='utf-8-sig').splitlines() if x.startswith('*')]
    base = ['Fallout4.esm','DLCRobot.esm','DLCworkshop01.esm','DLCCoast.esm','DLCworkshop02.esm','DLCworkshop03.esm','DLCNukaWorld.esm']
    order = base + [x for x in active if x.lower() not in {y.lower() for y in base}]
    paths = {x: providers.get(x.lower(), ('game',GAME/x))[1] for x in order}
    assert all(p.is_file() for p in paths.values())
    return folders, order, paths

def canon(r, fid):
    if not fid: return None
    i = fid >> 24
    assert i <= len(r['masters'])
    return (r['masters'][i] if i < len(r['masters']) else r['plugin']).lower()+':'+f'{fid&0xffffff:06X}'

def main():
    folders, order, paths = inventory()
    bases, cells, optics, locations = {}, {}, {}, {}
    original_bases = {}
    for name in order:
        for r in plugin_records(paths[name], {'STAT','SCOL','MSTT','ACTI','FURN','CONT','OMOD','LCTN'}):
            d = dict(r['fields'])
            edid = d.get('EDID',b'').rstrip(b'\0').decode(errors='replace')
            model = d.get('MODL',b'').rstrip(b'\0').decode(errors='replace')
            row = {'key':r['key'],'sig':r['sig'],'edid':edid,'model':model,'plugin':name,'flags':r['flags']}
            if r['sig'] == 'OMOD':
                if re.search(r'G33|Magnif|EXPS|Eotech', edid+' '+model, re.I):
                    row['fields'] = [(t,v.hex()) for t,v in r['fields']]
                    optics[r['key']] = row
            elif r['sig'] == 'LCTN':
                if re.search('Cambridge', edid, re.I): locations[r['key']] = row
            else:
                if name == 'Fallout4.esm': original_bases[r['key']] = row
                bases[r['key']] = row
        for r in read_records(paths[name], {'TES4','CELL'}):
            if r['sig'] == 'CELL': cells[r['key']] = r
    cambridge = {k:v for k,v in cells.items() if v['grid'] is not None and v['world']=='fallout4.esm:00003C' and 'cambridge' in v['edid'].lower()}
    vehicle_pattern = r'(?i)(?:vehicles?[\\/]|(?:^|[_\\/])(?:car|cars|bus|buses|truck|van|taxi|sedan|coupe|stationwagon|vehicle)|(?:wreck|carwreck|buswreck))'
    vehicle_bases = {k:v for k,v in bases.items() if re.search(vehicle_pattern, v['edid']+' '+v['model']) or re.search(vehicle_pattern, original_bases.get(k,{}).get('model',''))}
    # Audit the whole named Cambridge district, including later winning overrides.
    refs = {}
    for name in order:
        for r in read_records(paths[name], {'TES4','REFR'}):
            if r['sig'] == 'REFR' and (r['cell'] in cambridge or r['key'] in refs):
                refs[r['key']] = dict(r, plugin=name)
    candidates = []
    for k,r in refs.items():
        if r['base'] not in vehicle_bases: continue
        b = vehicle_bases[r['base']]
        cell = cells.get(r['cell'],{})
        candidates.append(dict(r,base_object=b,cell_name=cell.get('edid'),grid=cell.get('grid'),combined=any(x[0]==k for x in cell.get('xcri',[]))))
    result = {'order':order,'paths':{k:str(v) for k,v in paths.items()},'locations':locations,'cambridge_cells':cambridge,'vehicle_bases':vehicle_bases,'original_vehicle_bases':{k:v for k,v in original_bases.items() if k in vehicle_bases},'cambridge_vehicle_refs':candidates,'optics':optics}
    (HERE/'build_audit.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({'plugins':len(order),'cambridge_cells':len(cambridge),'vehicle_bases':len(vehicle_bases),'cambridge_vehicle_refs':len(candidates),'optics':len(optics),'candidate_base_counts':dict(Counter((r['base_object']['sig']+' '+r['base_object']['edid']+' ['+r['base_object']['plugin']+']') for r in candidates if not r['deleted'] and not r['initially_disabled']))},indent=2),flush=True)

if __name__ == '__main__': main()
