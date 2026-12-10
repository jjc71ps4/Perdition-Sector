"""Create a repeatable static-road-vehicle removal plan; never edit runtime data."""
from audit_build import inventory, ROOT, HERE, canon
from plugin_io import read_raw, canonical
from collections import Counter
import hashlib,json,re,struct,csv

def main():
    folders,order,paths=inventory()
    cells={};bases={};kb=set();original={};locations={}
    for name in order:
        for r in read_raw(paths[name],{'CELL','STAT','SCOL','MSTT','ACTI','CONT','FURN','LCTN'}):
            d=r['d'];k=r['key']
            if r['sig']=='CELL' and r['world']=='fallout4.esm:00003C':
                cells[k]={'key':k,'edid':d.get('EDID',b'').rstrip(b'\0').decode(),'grid':list(struct.unpack_from('<ii',d['XCLC'])) if 'XCLC' in d else None,'plugin':name,'rvis':canonical(struct.unpack('<I',d['RVIS'])[0],r['masters'],name) if 'RVIS' in d else None}
            elif r['sig']=='LCTN':
                locations[k]={'edid':d.get('EDID',b'').rstrip(b'\0').decode(),'parent':canonical(struct.unpack('<I',d['PNAM'])[0],r['masters'],name) if 'PNAM' in d else None}
            elif r['sig']!='TES4':
                row={'key':k,'sig':r['sig'],'edid':d.get('EDID',b'').rstrip(b'\0').decode(),'model':d.get('MODL',b'').rstrip(b'\0').decode(),'plugin':name}
                bases[k]=row
                if name=='Fallout4.esm':original[k]=row
                if 'modernvehicles' in name.lower():kb.add(k)
    # Commonwealth city streets, excluding Charlestown beyond the river,
    # Lexington to the north, and Boston on the south/east banks.
    def district(c):
        if c['grid'] is None:return False
        x,y=c['grid']
        return (-9<=x<=0 and -1<=y<=4) or (1<=x<=2 and 0<=y<=3)
    region={k:v for k,v in cells.items() if district(v)}
    refs={};held=[]
    for name in order:
        for r in read_raw(paths[name],{'REFR'}):
            if r['sig']!='REFR' or not(r['cell'] in region or r['key'] in refs):continue
            d=r['d'];base=canonical(struct.unpack('<I',d['NAME'])[0],r['masters'],name) if 'NAME' in d else refs.get(r['key'],{}).get('base')
            refs[r['key']]={'key':r['key'],'base':base,'cell':r['cell'],'world':r['world'],'plugin':name,'flags':r['flags'],'persistent':r['persistent'],'fields':[t for t,v in r['fields']],'position':list(struct.unpack('<6f',d['DATA'])) if len(d.get('DATA',b''))==24 else None}
    selected=[];excluded=[];already=[]
    for k,r in refs.items():
        b=bases.get(r['base'],{});o=original.get(r['base'],b)
        model=o.get('model','').replace('\\','/').lower();edid=o.get('edid','').lower()
        # Exact model family and record class, not a substring search for "car".
        automotive=model.startswith('vehicles/automotive/')
        road=automotive and re.match(r'(?:car|coupe|sedan|sportscar|stationwagon|pickuptruck|truck0|truckhulk|bus|minicar|fusionflea|vaulttecvan|streetcleaner)',edid)
        bus=model.startswith('setdressing/vehicles/') and re.match(r'bus(?!stop)',edid)
        if not(road or bus):continue
        row=dict(r,base_object=b,original_base=o,cell_name=region.get(r['cell'],{}).get('edid',''),grid=region.get(r['cell'],{}).get('grid'))
        if r['flags']&(0x20|0x800):already.append(row);continue
        reasons=[]
        if r['base'] in kb:reasons.append('KB47 replacement base')
        if b.get('sig') not in {'STAT','SCOL'}:reasons.append('not static scenery')
        if r['persistent'] or r['flags']&0x400:reasons.append('persistent reference')
        if set(r['fields'])&{'VMAD','XESP','XTEL','XLKR','XLRT','XLCN','XOWN','XLYR','XWPG','XIS2'}:reasons.append('linked/scripted/owned/layered reference needs review')
        if r['cell'] not in region or r['world']!='fallout4.esm:00003C':reasons.append('outside region')
        if reasons:excluded.append(dict(row,reasons=reasons))
        else:selected.append(row)
    groups={cells[r['cell']]['rvis'] or r['cell'] for r in selected}
    targets={k:v for k,v in cells.items() if v['rvis'] in groups or k in groups}
    result={'status':'planned; runtime unchanged','region_definition':'Commonwealth grid x=-9..0,y=-1..4 plus x=1..2,y=0..3; Cambridge city streets','order':order,'paths':{n:str(p) for n,p in paths.items()},'source_hashes':{n:hashlib.sha256(p.read_bytes()).hexdigest() for n,p in paths.items()},'kb47_bases':sorted(kb),'region':region,'selected':selected,'excluded':excluded,'already_removed':already,'rebuild_cells':targets,'visibility_centers':sorted(groups)}
    (HERE/'cambridge_plan.json').write_text(json.dumps(result,indent=2))
    columns=['reference','base','name','cell','grid','x','y','z']
    with (HERE/'cambridge_removals.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(columns)
        for r in selected:w.writerow([r['key'],r['base'],r['base_object']['edid'],r['cell_name'],r['grid']]+(r['position'] or [None]*6)[:3])
    print(json.dumps({'region_cells':len(region),'removals':len(selected),'already_removed':len(already),'excluded':len(excluded),'rebuild_cells':len(targets),'centers':sorted(groups),'selected_types':dict(Counter(r['base_object']['edid'] for r in selected))},indent=2))
    print('District locations:',[(v['grid'],v['edid']) for v in region.values() if v['edid']])

if __name__=='__main__':main()
