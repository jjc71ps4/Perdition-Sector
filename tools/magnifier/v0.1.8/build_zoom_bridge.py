"""Hash-bound zoom bridge layered on the accepted Side Aim startup repair.

ChangeZoomData(0/1) and every other existing argument retain their original
entry. Private arguments 100500..110000 apply an explicitly requested 0.5..10
FOV multiplier to the current private weapon instance and Side Aim's caches.
The 0x20EEEEEE private family atomically reduces a current loaded count to a
requested count only if it still equals the expected count. Both use 12 bits.
No game process is opened and no ammo inventory/equipment state is written.
"""
from pathlib import Path
import hashlib, importlib.util, json, struct
import pefile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
BASELINE=ROOT/'mods/Perdition New Game - Test/F4SE/Plugins/SideAimAni.dll'
EXPECTED='7cb376ba1ebd7f787cb2f962a97616561466417887008cf4a6f513c9592d7532'
EXPECTED_GARDEN='7759b8efbf20919fe8785cac6b7acb11a32b309e2a7732181cb1ce8dc3373f5b'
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
    c.emit('89d025000000ff3d00000020')         # (edx & FF000000) == 20000000
    c.branch('0f84','ammo')
    c.emit('81fa400d0300')                    # 200000: original folded distance
    c.branch('0f84','eye_fold')
    c.emit('81fa410d0300')                    # 200001: original raised distance
    c.branch('0f84','eye_raise')
    c.emit('81fa94880100')                    # cmp edx,100500
    c.branch('0f8c','passthrough')
    c.emit('81fab0ad0100')                    # cmp edx,110000
    c.branch('0f8f','passthrough')
    c.emit('4531db')                          # r11d=0 for existing FOV request
    c.branch('e9','zoom_guard')
    c.label('eye_fold');c.emit('41bb01000000')
    c.branch('e9','zoom_guard')
    c.label('eye_raise');c.emit('41bb02000000')
    c.label('zoom_guard')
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
    c.emit('4585db');c.branch('0f85','apply_eye')
    c.emit('81eaa0860100f30f2ac2')            # xmm0=(request-100000)
    c.rip('f30f5905',data_rva)               # * 0.001
    c.rip('f30f1105',NORMAL_FOV)             # original normal-aim cache
    c.rip('f30f1105',SAVED_FOV)              # saved zoom snapshot
    c.emit('4585d2')
    c.branch('0f85','success')               # preserve active canted zoom
    c.rip('f30f1105',ACTIVE_FOV)
    c.emit('f3410f114120')                   # live private zoomData.FOV
    c.label('success');c.emit('b801000000c3')
    c.label('apply_eye')
    c.rip('488d05',data_rva)
    c.emit('f3420f100498')                    # xmm0=table[r11d] (0 or -15)
    c.rip('f30f1105',NORMAL_FOV+8)            # normal camera offset Y
    c.rip('f30f1105',SAVED_FOV+16)            # original snapshot camera Y
    c.emit('4585d2');c.branch('0f85','success')
    c.rip('f30f1105',ACTIVE_FOV+8)
    c.emit('f3410f114130')                    # private live camera offset Y
    c.branch('e9','success')
    c.label('fail');c.emit('31c0c3')
    c.label('passthrough');c.rip('e9',previous_entry)
    c.label('ammo')
    c.emit('4189d3')                          # r11d=packed expected/desired
    c.rip('488b05',PLAYER)
    c.emit('4885c0');c.branch('0f84','fail')
    c.emit('488b80000300004885c0')             # process
    c.branch('0f84','fail')
    c.emit('488b40084885c0')                   # middleHigh
    c.branch('0f84','fail')
    c.emit('83b89802000000')                   # nonempty equipped entries
    c.branch('0f84','fail')                    # current gun is identified below
    c.emit('488b80880200004885c0')             # entry array
    c.branch('0f84','fail')
    c.emit('4c8b004d85c0')                     # r8=weapon base
    c.branch('0f84','fail')
    c.emit('4180781a2b');c.branch('0f85','fail')
    c.emit('4c8b48084d85c9')                   # r9=instance
    c.branch('0f84','fail')
    c.emit('4d8d90980100004d39d1')             # reject shared base instance
    c.branch('0f84','fail')
    c.emit('4180b93701000009');c.branch('0f85','fail')
    c.rip('4c3b0d',CURRENT_INSTANCE)
    c.branch('0f85','fail')
    c.emit('4c8b50204d85d2')                   # r10=EquippedWeaponData*
    c.branch('0f84','fail')
    c.emit('4489d8c1e80c25ff0f0000')           # eax=expected (12 bits)
    c.emit('4181e3ff0f00004139c3')             # r11d=desired; cmp desired,expected
    c.branch('0f83','fail')                    # never increase or rewrite equal
    c.emit('f0450fb15a18')                    # lock cmpxchg [r10+18],r11d
    c.emit('0f94c00fb6c0c3')                  # return CAS succeeded
    # Leaf/tail-call code: no stack allocation or nonvolatile register changes.
    return c.finish(),struct.pack('<fff',0.001,0.0,-15.0)

def build():
    eye=json.loads((HERE/'eye_relief_sources.json').read_text())
    assert {r['request']:r['camera_y'] for r in eye['values']}=={200000:0.0,200001:-15.0}
    assert hashlib.sha256(Path(eye['base_zoom_path']).read_bytes()).hexdigest()==eye['base_zoom_sha256']
    for row in eye['values']:
        assert hashlib.sha256(Path(row['winning_path']).read_bytes()).hexdigest()==row['sha256']
    garden=ROOT/'mods/Garden of Eden Papyrus Script Extender 23.8 - Perdition/F4SE/Plugins/GardenOfEdenPapyrusExtender.dll'
    assert hashlib.sha256(garden.read_bytes()).hexdigest()==EXPECTED_GARDEN,'Unsupported ammo-layout reference'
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
    manifest={'version':'0.1.8','baseline':str(BASELINE),'baseline_sha256':EXPECTED,
              'sha256':hashlib.sha256(out).hexdigest(),'code_rva':cr,'data_rva':dr,
              'previous_entry':previous_entry,'entry_before':entry.hex(),
              'entry_after':jump(ENTRY,cr,7).hex(),'bytes':len(out),
              'no_ammo_inventory_or_equipment_writes':True,
              'loaded_ammo_write':'atomic decrease only, expected current count must match',
              'loaded_ammo_layout_evidence':{'path':str(garden),'sha256':hashlib.sha256(garden.read_bytes()).hexdigest(),
                  'getter_rva':'0x39130','setter_rva':'0x392D0',
                  'equip_entry_ammo_data_offset':'0x20','loaded_ammo_offset':'0x18'},
              'authored_mk18_eye_relief':eye,
              'existing_startup_repair_retained':True,
              'runtime_tested':False}
    (HERE/'native_manifest.json').write_text(json.dumps(manifest,indent=2))
    print(json.dumps({'native_zoom_bridge_built':True,'code_bytes':len(code),'dll_sha256':manifest['sha256']}))
    return manifest

if __name__=='__main__':build()
