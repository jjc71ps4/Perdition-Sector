"""Retire noncombined Pulowski doors without editing any CELL/optimization data."""
from pathlib import Path
import hashlib,json,struct,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
MOD='Perdition Preservation Shelter Removal - Test'
NAME='PSPreservationRemoval.esp'
PACKAGE=HERE/'package'/MOD
SOURCE=PACKAGE/'Scripts/Source/User'
sys.path.insert(0,str(ROOT/'Development/MomentaryFlashlight/v0.1.0'))
import build_flashlight as builder

def main():
    audit=json.loads((HERE/'world_audit.json').read_text())
    refs=[r for r in audit['shelters'] if not r['flags']&(0x20|0x800)]
    assert len(refs)==42
    assert all(not r['optimization_membership']['combined'] and not r['optimization_membership']['visible'] for r in refs)
    SOURCE.mkdir(parents=True,exist_ok=True)
    rows=[]
    for i,r in enumerate(refs):
        plugin,fid=r['key'].split(':')
        rows.extend([f'    if index == {i}',f'        return Game.GetFormFromFile(0x{fid}, "{plugin}") as ObjectReference','    endif'])
    source='''Scriptname PSPreservationRetirement extends Quest
int NextShelter = 0

Event OnInit()
    StartTimer(1.0, 100)
EndEvent
Event OnQuestInit()
    StartTimer(1.0, 100)
EndEvent
Event Actor.OnPlayerLoadGame(Actor sender)
    CancelTimer(101)
    StartTimer(0.5, 100)
EndEvent
Event OnTimer(int id)
    Actor player = Game.GetPlayer()
    if !player || !player.Is3DLoaded() || Utility.IsInMenuMode()
        StartTimer(0.5, id)
        return
    endif
    if id == 100
        RegisterForRemoteEvent(player, "OnPlayerLoadGame")
        NextShelter = 0
        StartTimer(0.1, 101)
    elseif id == 101
        int stop = NextShelter + 6
        while NextShelter < stop && NextShelter < 42
            ObjectReference shelter = KnownShelter(NextShelter)
            if shelter
                PulowskShelterScript script = shelter as PulowskShelterScript
                if script
                    script.RetireShelter()
                elseif shelter.GetBaseObject() == Game.GetFormFromFile(0x04AA97, "Fallout4.esm") || shelter.GetBaseObject() == Game.GetFormFromFile(0x184FD0, "Fallout4.esm")
                    shelter.BlockActivation(true)
                    shelter.DisableNoWait()
                endif
            endif
            NextShelter += 1
        endwhile
        if NextShelter < 42
            StartTimer(0.1, 101)
        else
            Debug.Trace("PSPreservation: known shelter cleanup complete; base-script load hook covers other/spawned shelters.")
        endif
    endif
EndEvent

ObjectReference Function KnownShelter(int index)
'''+ '\n'.join(rows)+'''
    return None
EndFunction
'''
    (SOURCE/'PSPreservationRetirement.psc').write_text(source)
    builder.HERE=HERE;builder.PACKAGE=PACKAGE;builder.PLUGIN=NAME
    for script in ['PulowskShelterScript','PSPreservationRetirement']:
        builder.SCRIPT=script
        builder.compile_script(ROOT,Path(r'C:\_Fallout 4'),ROOT/'mods/Garden of Eden Papyrus Script Extender 23.8 - Perdition')
        (HERE/'compile.log').replace(HERE/(script+'.compile.log'))
    sub=builder.subrecord
    head=sub('HEDR',struct.pack('<fII',1.0,1,0x801))+sub('CNAM',b'Perdition Sector\0')+sub('SNAM',b'Global Pulowski door retirement; no world geometry changes\0')+sub('MAST',b'Fallout4.esm\0')+sub('DATA',b'\0'*8)
    name=b'PSPreservationRetirement'
    vmad=struct.pack('<HHHH',6,2,1,len(name))+name+struct.pack('<BH',0,0)
    quest=sub('EDID',b'PSPreservationRetirementQuest\0')+sub('VMAD',vmad)+sub('DNAM',bytes.fromhex('110100270000000000000000'))+sub('NEXT',b'')+sub('ANAM',struct.pack('<I',0))
    body=builder.record('QUST',quest,0x01000800)
    group=struct.pack('<4sI4sIHHHH',b'GRUP',len(body)+24,b'QUST',0,0,0,0,0)
    (PACKAGE/NAME).write_bytes(builder.record('TES4',head)+group+body)
    (PACKAGE/'Seq').mkdir(exist_ok=True)
    (PACKAGE/'Seq/PSPreservationRemoval.seq').write_bytes(struct.pack('<I',0x01000800))
    (PACKAGE/'meta.ini').write_text('[General]\nversion=0.2.0\nnotes=Global Pulowski door removal and owned-light/ambient-scene cleanup. No CELL, precombine or visibility overrides.\n')
    result={'mod':MOD,'plugin':NAME,'known_shelters':[r['key'] for r in refs],
            'covers_bases':['fallout4.esm:04AA97','fallout4.esm:184FD0'],
            'no_cell_or_precombine_changes':True,'runtime_tested':False,
            'files':{p.relative_to(PACKAGE).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in PACKAGE.rglob('*') if p.is_file()}}
    (HERE/'shelter_manifest.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({'shelter_module_built':True,'known_shelters':len(refs),'script_hook_covers_spawned_shelters':True,'world_geometry_records_changed':0}))

if __name__=='__main__':main()
