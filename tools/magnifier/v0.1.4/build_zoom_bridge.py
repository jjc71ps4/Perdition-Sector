"""Hash-bound zoom bridge layered on the accepted Side Aim startup repair.

ChangeZoomData(0/1) and every other existing argument retain their original
entry. Private arguments 100500..110000 apply an explicitly requested 0.5..10
FOV multiplier to the current private weapon instance and Side Aim's caches.
No game process is opened, no inventory/equipment/ammunition is written here.
"""
from pathlib import Path
import hashlib, importlib.util, json, struct
import pefile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
BASELINE=ROOT/'mods/Perdition New Game - Test/F4SE/Plugins/SideAimAni.dll'
EXPECTED='7cb376ba1ebd7f787cb2f962a97616561466417887008cf4a6f513c9592d7532'
ENTRY=0x7BD0
PLAYER=0x94570
CURRENT_INSTANCE=0x94578
NORMAL_FOV=0x94530
ACTIVE_FOV=0x92508
SIDE_STATE=0x92518
SAVED_FOV=0x94770

spec=importlib.util.spec_from_file_location('accepted_sideaim_builder',ROOT/'Development/SideAimInit/v0.1.1/build_patch.py')
old=importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
Code,align,jump=old.Code,old.align,old.jump

def assemble(code_rva,data_rva,previous_entry):
    c=Code(code_rva)
    c.emit('81fa94880100')                    # cmp edx,100500
    c.branch('0f8c','passthrough')
    c.emit('81fab0ad0100')                    # cmp edx,110000
    c.branch('0f8f','passthrough')
    c.rip('488b05',PLAYER)                    # rax=player
    c.emit('4885c0');c.branch('0f84','fail')
    c.emit('488b80000300004885c0')            # player->process
    c.branch('0f84','fail')
    c.emit('488b40084885c0')                  # process->middleHigh
    c.branch('0f84','fail')
    c.emit('83b89802000000')                  # equipData.count
    c.branch('0f84','fail')
    c.emit('488b80880200004885c0')            # equipData.entries
    c.branch('0f84','fail')
    c.emit('4c8b004d85c0')                    # r8=item base
    c.branch('0f84','fail')
    c.emit('4180781a2b')                     # formType WEAP
    c.branch('0f85','fail')
    c.emit('488b40084885c0')                  # rax=instanceData
    c.branch('0f84','fail')
    c.emit('4d8d88980100004c39c8')            # reject base-form InstanceData
    c.branch('0f84','fail')
    c.emit('80b83701000009')                  # gun animation type
    c.branch('0f85','fail')
    c.rip('483b05',CURRENT_INSTANCE)          # must be Side Aim's current instance
    c.branch('0f85','fail')
    c.emit('4c8b88900000004d85c9')            # r9=zoomData
    c.branch('0f84','fail')
    c.emit('4d3b8828020000')                  # reject base-form shared zoomData
    c.branch('0f84','fail')
    c.rip('448b15',SIDE_STATE)               # r10d=0 normal / 1 canted
    c.emit('4183fa01')
    c.branch('0f87','fail')
    c.emit('81eaa0860100f30f2ac2')            # xmm0=(request-100000)
    c.rip('f30f5905',data_rva)               # * 0.001
    c.rip('f30f1105',NORMAL_FOV)             # original normal-aim cache
    c.rip('f30f1105',SAVED_FOV)              # saved zoom snapshot
    c.emit('4585d2')
    c.branch('0f85','success')               # preserve active canted zoom
    c.rip('f30f1105',ACTIVE_FOV)
    c.emit('f3410f114120')                   # live private zoomData.FOV
    c.label('success');c.emit('b801000000c3')
    c.label('fail');c.emit('31c0c3')
    c.label('passthrough');c.rip('e9',previous_entry)
    # Leaf/tail-call code: no stack allocation or nonvolatile register changes.
    return c.finish(),struct.pack('<f',0.001)

def build():
    before=BASELINE.read_bytes()
    assert hashlib.sha256(before).hexdigest()==EXPECTED,'Unsupported Side Aim baseline'
    pe=pefile.PE(data=before)
    entry=pe.get_data(ENTRY,7)
    assert entry==bytes.fromhex('e92b5409009090')
    previous_entry=ENTRY+5+struct.unpack_from('<i',entry,1)[0]
    cr=align(pe.OPTIONAL_HEADER.SizeOfImage,pe.OPTIONAL_HEADER.SectionAlignment)
    dr=cr+0x1000
    code,data=assemble(cr,dr,previous_entry)
    assert len(code)<0x1000
    out=bytearray(before)
    site=pe.get_offset_from_rva(ENTRY)
    out[site:site+7]=jump(ENTRY,cr,7)
    count=pe.FILE_HEADER.NumberOfSections
    table=pe.sections[0].get_file_offset()
    assert table+(count+2)*40<=pe.OPTIONAL_HEADER.SizeOfHeaders
    assert not any(out[table+count*40:table+(count+2)*40])
    headers=[]
    for name,rva,body,flags in [(b'.psmag',cr,code,0x60000020),(b'.psmgdat',dr,data,0x40000040)]:
        raw=align(len(out),pe.OPTIONAL_HEADER.FileAlignment)
        size=align(len(body),pe.OPTIONAL_HEADER.FileAlignment)
        out.extend(b'\0'*(raw-len(out)))
        out.extend(body+b'\0'*(size-len(body)))
        headers.append(struct.pack('<8sIIIIIIHHI',name,len(body),rva,size,raw,0,0,0,0,flags))
    out[table+count*40:table+(count+2)*40]=b''.join(headers)
    struct.pack_into('<H',out,pe.FILE_HEADER.get_field_absolute_offset('NumberOfSections'),count+2)
    struct.pack_into('<I',out,pe.OPTIONAL_HEADER.get_field_absolute_offset('SizeOfImage'),align(dr+len(data),pe.OPTIONAL_HEADER.SectionAlignment))
    struct.pack_into('<I',out,pe.OPTIONAL_HEADER.get_field_absolute_offset('SizeOfCode'),pe.OPTIONAL_HEADER.SizeOfCode+align(len(code),pe.OPTIONAL_HEADER.FileAlignment))
    struct.pack_into('<I',out,pe.OPTIONAL_HEADER.get_field_absolute_offset('SizeOfInitializedData'),pe.OPTIONAL_HEADER.SizeOfInitializedData+align(len(data),pe.OPTIONAL_HEADER.FileAlignment))
    patched=pefile.PE(data=bytes(out))
    struct.pack_into('<I',out,pe.OPTIONAL_HEADER.get_field_absolute_offset('CheckSum'),patched.generate_checksum())
    dest=HERE/'package/F4SE/Plugins/SideAimAni.dll'
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(out)
    manifest={'version':'0.1.3','baseline':str(BASELINE),'baseline_sha256':EXPECTED,
              'sha256':hashlib.sha256(out).hexdigest(),'code_rva':cr,'data_rva':dr,
              'previous_entry':previous_entry,'entry_before':entry.hex(),
              'entry_after':jump(ENTRY,cr,7).hex(),'bytes':len(out),
              'no_inventory_or_ammunition_writes':True,'existing_startup_repair_retained':True,
              'runtime_tested':False}
    (HERE/'native_manifest.json').write_text(json.dumps(manifest,indent=2))
    print(json.dumps({'native_zoom_bridge_built':True,'code_bytes':len(code),'dll_sha256':manifest['sha256']}))
    return manifest

if __name__=='__main__':build()
