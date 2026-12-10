"""Extract Set-Float zoom directly from winning OMOD wire data.

The installed F4SE GetPropertyModifiers implementation leaves Set-Float values
at zero. Generate this small supported-optic lookup from the authoritative
plugin records instead, keeping source hashes in the build/installation receipt.
"""
from pathlib import Path
import hashlib,json,math,struct,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'Development/WorldCleanup/v0.1.0'))
from audit_build import inventory
from plugin_io import read_raw

KEYS=['mk18.esp:001F8A','mk18_deluxe.esp:000043',
      'huk_hk416.esp:00CE86','huk_hk416.esp:00D621']
BEGIN='; BEGIN GENERATED OPTIC ZOOM LOOKUP'
END='; END GENERATED OPTIC ZOOM LOOKUP'

def extract(data):
    assert len(data)>=32 and data[10:14]==b'WEAP'
    count=struct.unpack_from('<I',data,4)[0]
    start=len(data)-24*count
    assert 28<=start<=256 and 0<count<128
    rows=[struct.unpack_from('<IIIfff',data,start+24*i) for i in range(count)]
    assert all(0<=r[0]<=6 and 0<=r[1]<=5 and 0<=r[2]<=100 for r in rows)
    matches=[r for r in rows if r[2]==49]
    assert len(matches)==1 and matches[0][:3]==(1,0,49),'Requires one Set-Float zoom modifier'
    value=matches[0][3]
    assert math.isfinite(value) and 0.5<=value<=10.0
    return value

def main():
    _,order,paths=inventory();winners={}
    for name in order:
        for r in read_raw(paths[name],{'OMOD'}):
            if r['key'] in KEYS:winners[r['key']]=(r,paths[name])
    assert set(winners)==set(KEYS)
    rows=[]
    code=[BEGIN,'float Function AuthoredOpticZoom(ObjectMod optic)']
    for key in KEYS:
        r,p=winners[key];value=extract(r['d']['DATA']);plugin,fid=key.split(':')
        code.extend([f'    if optic == Game.GetFormFromFile(0x{fid}, "{plugin}") as ObjectMod',
                     f'        return {value:.6f}','    endif'])
        rows.append({'key':key,'fov_multiplier':value,'winning_plugin':r['plugin'],
                     'winning_path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
                     'data_sha256':hashlib.sha256(r['d']['DATA']).hexdigest()})
    code.extend(['    return -1.0','EndFunction',END])
    source=HERE/'package/Scripts/Source/User/PSMagnifierController.psc'
    text=source.read_text()
    if BEGIN in text:
        a=text.index(BEGIN);b=text.index(END,a)+len(END)
        text=text[:a]+'\n'.join(code)+text[b:]
    else:text=text.rstrip()+'\n\n'+'\n'.join(code)+'\n'
    source.write_text(text)
    (HERE/'optic_zoom_sources.json').write_text(json.dumps({'values':rows,'source':'winning OMOD DATA Set-Float target 49'},indent=2))
    print(json.dumps({'extracted_zoom_values':{r['key']:r['fov_multiplier'] for r in rows}}))

if __name__=='__main__':main()
