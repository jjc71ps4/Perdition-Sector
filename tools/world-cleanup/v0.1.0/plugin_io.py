"""Streaming Fallout 4 records, preserving canonical IDs and world/cell scope."""
from pathlib import Path
import struct, zlib

def fields(blob):
    pos=0; extended=None
    while pos<len(blob):
        tag,size=struct.unpack_from('<4sH',blob,pos);pos+=6
        if tag==b'XXXX':
            assert size==4
            extended=struct.unpack_from('<I',blob,pos)[0];pos+=4;continue
        if extended is not None:size,extended=extended,None
        assert pos+size<=len(blob)
        yield tag.decode(),blob[pos:pos+size];pos+=size
    assert pos==len(blob)

def canonical(fid,masters,name):
    if not fid:return None
    index=fid>>24
    # Older CK-authored files can retain their own creation-time file index.
    # Anything beyond the declared master table belongs to the current file.
    return (masters[index] if index<len(masters) else name).lower()+':'+f'{fid&0xffffff:06X}'

def read_raw(path,wanted):
    path=Path(path);masters=[];groups=[]
    with path.open('rb') as stream:
        end=path.stat().st_size
        while stream.tell()<end:
            start=stream.tell()
            while groups and start>=groups[-1][0]:groups.pop()
            h=stream.read(24);assert len(h)==24
            sig,size,flags,fid=struct.unpack_from('<4sIII',h)
            if sig==b'GRUP':
                kind=struct.unpack_from('<i',h,12)[0]
                groups.append((start+size,kind,struct.unpack_from('<I',h,8)[0]));continue
            assert start+24+size<=end
            if sig!=b'TES4' and sig.decode() not in wanted:stream.seek(size,1);continue
            blob=stream.read(size)
            if flags&0x40000:
                expected=struct.unpack_from('<I',blob)[0];blob=zlib.decompress(blob[4:]);assert len(blob)==expected
            ff=list(fields(blob));d=dict(ff)
            if sig==b'TES4':masters=[v.rstrip(b'\0').decode() for t,v in ff if t=='MAST']
            world=next((canonical(v,masters,path.name) for _,k,v in reversed(groups) if k==1),None)
            cell=next((canonical(v,masters,path.name) for _,k,v in reversed(groups) if k==6),None)
            yield {'sig':sig.decode(),'fid':fid,'key':canonical(fid,masters,path.name),'flags':flags,'header':h,'blob':blob,'fields':ff,'d':d,'masters':masters[:],'plugin':path.name,'world':world,'cell':cell,'persistent':any(k==8 for _,k,_ in groups)}

def sub(tag,data):
    if len(data)>65535:return b'XXXX'+struct.pack('<HI',4,len(data))+tag.encode()+b'\0\0'+data
    return tag.encode()+struct.pack('<H',len(data))+data

def record(sig,blob,fid=0,flags=0,header=None):
    if header:
        return header[:4]+struct.pack('<II',len(blob),flags)+struct.pack('<I',fid)+header[16:]+blob
    return struct.pack('<4sIIIIHH',sig.encode(),len(blob),flags,fid,0,131,0)+blob

def group(label,kind,body):
    if isinstance(label,int):label=struct.pack('<I',label)
    return struct.pack('<4sI4siIHH',b'GRUP',len(body)+24,label,kind,0,0,0)+body
