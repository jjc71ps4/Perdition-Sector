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
from plugin_io import read_raw,canonical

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
    _,order,paths=inventory();winners={};weapon=None;zooms={}
    for name in order:
        for r in read_raw(paths[name],{'OMOD','WEAP','ZOOM'}):
            if r['key'] in KEYS:winners[r['key']]=(r,paths[name])
            if r['key']=='mk18.esp:000F9D':weapon=(r,paths[name])
            if r['sig']=='ZOOM':zooms[r['key']]=(r,paths[name])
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
    code.extend(['    return -1.0','EndFunction'])
    assert weapon is not None
    wr,wp=weapon
    zoom_key=canonical(struct.unpack('<I',wr['d']['WZMD'])[0],wr['masters'],wr['plugin'])
    zr,zp=zooms[zoom_key]
    base_y=struct.unpack_from('<f',zr['d']['GNAM'],16)[0]
    assert base_y==0.0,'Unsupported original MK18 camera distance'
    eye=[]
    for key,expected_y,request in [('mk18.esp:001F8A',-15.0,200001),('mk18_deluxe.esp:000043',0.0,200000)]:
        r,p=winners[key];data=r['d']['DATA'];count=struct.unpack_from('<I',data,4)[0]
        start=len(data)-count*24
        camera=[struct.unpack_from('<IIIfff',data,start+i*24) for i in range(count)]
        camera=[row for row in camera if row[2]==71]
        if key.startswith('mk18_deluxe'):
            assert not camera,'Folded optic no longer inherits base distance'
            y=base_y
        else:
            assert len(camera)==1 and camera[0][:3]==(1,2,71) and camera[0][4]==0.0
            y=base_y+camera[0][3]
        assert y==expected_y
        eye.append({'key':key,'camera_y':y,'request':request,'winning_path':str(p),
                    'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    code.extend(['','int Function AuthoredEyeReliefRequest(ObjectMod optic)'])
    for row in eye:
        plugin,fid=row['key'].split(':')
        code.extend([f'    if optic == Game.GetFormFromFile(0x{fid}, "{plugin}") as ObjectMod',
                     f'        return {row["request"]}','    endif'])
    code.extend(['    return -1','EndFunction',END])
    source=HERE/'package/Scripts/Source/User/PSMagnifierController.psc'
    text=source.read_text()
    if BEGIN in text:
        a=text.index(BEGIN);b=text.index(END,a)+len(END)
        text=text[:a]+'\n'.join(code)+text[b:]
    else:text=text.rstrip()+'\n\n'+'\n'.join(code)+'\n'
    source.write_text(text)
    (HERE/'optic_zoom_sources.json').write_text(json.dumps({'values':rows,'source':'winning OMOD DATA Set-Float target 49'},indent=2))
    (HERE/'eye_relief_sources.json').write_text(json.dumps({'values':eye,'base_zoom_key':zoom_key,
         'base_camera_y':base_y,'base_zoom_path':str(zp),'base_zoom_sha256':hashlib.sha256(zp.read_bytes()).hexdigest(),
         'weapon_path':str(wp),'weapon_sha256':hashlib.sha256(wp.read_bytes()).hexdigest(),
         'source':'Original base ZOOM GNAM Camera Offset.Y plus winning optic modifier'},indent=2))
    print(json.dumps({'extracted_zoom_values':{r['key']:r['fov_multiplier'] for r in rows}}))

if __name__=='__main__':main()
