"""Compile the isolated utility quest using installed authoritative declarations."""
from pathlib import Path
import sys, json, struct, shutil, subprocess, tempfile, hashlib
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PACKAGE=HERE/'package'
SCRIPT='PSMagnifierController'
PLUGIN='Perdition Magnifier Toggle.esp'
sys.path.insert(0,str(ROOT/'Development/MomentaryFlashlight/v0.1.0'))
import build_flashlight as builder

def make_quest():
    sub=builder.subrecord
    head=sub('HEDR',struct.pack('<fII',1.0,1,0x801))+sub('CNAM',builder.zstring('Faust'))+sub('SNAM',builder.zstring('Perdition Sector magnifier controls 0.1.0'))+sub('MAST',builder.zstring('Fallout4.esm'))+sub('DATA',b'\0'*8)
    name=SCRIPT.encode();vmad=struct.pack('<HHHH',6,2,1,len(name))+name+struct.pack('<BH',0,0)
    quest=sub('EDID',builder.zstring('PSMagnifierControllerQuest'))+sub('VMAD',vmad)+sub('DNAM',bytes.fromhex('110100270000000000000000'))+sub('NEXT',b'')+sub('ANAM',struct.pack('<I',0))
    body=builder.record('QUST',quest,0x01000800)
    group=struct.pack('<4sI4sIHHHH',b'GRUP',len(body)+24,b'QUST',0,0,0,0,0)
    (PACKAGE/PLUGIN).write_bytes(builder.record('TES4',head)+group+body)
    (PACKAGE/'Seq').mkdir(exist_ok=True)
    (PACKAGE/'Seq/Perdition Magnifier Toggle.seq').write_bytes(struct.pack('<I',0x01000800))

def main():
    config={'modName':'PSMagnifier','displayName':'Perdition - Magnifier','minMcmVersion':1,'content':[
      {'type':'text','text':'Mouse wheel up raises the magnifier; down folds it away while aiming. F8 toggles either state with the weapon drawn.'},
      {'type':'switcher','id':'bEnabled:General','text':'Enable magnifier controls','valueOptions':{'sourceType':'ModSettingBool'}},
      {'type':'switcher','id':'bWheel:General','text':'Mouse wheel while aiming','help':'Only supported magnifier attachments respond. The script does not consume Fallout camera input; disable this if another wheel mod conflicts.','valueOptions':{'sourceType':'ModSettingBool'}},
      {'type':'switcher','id':'bF8:General','text':'Use F8 as a toggle','help':'Turn this off if you prefer the custom key below.','valueOptions':{'sourceType':'ModSettingBool'}},
      {'type':'hotkey','id':'MagnifierToggle','text':'Custom magnifier toggle','help':'Choose a keyboard or mouse button. Disable the F8 option above if you want only this binding.'},
      {'type':'text','text':'Install a magnifier at a workbench first. Normal EXPS sights do not gain a free magnifier. Reloading, firing, menus, and holstered weapons block switching.'}]}
    dest=PACKAGE/'MCM/Config/PSMagnifier';dest.mkdir(parents=True,exist_ok=True)
    (dest/'config.json').write_text(json.dumps(config,indent=2)+'\n')
    (dest/'settings.ini').write_text('[General]\nbEnabled=1\nbWheel=1\nbF8=1\n')
    (dest/'keybinds.json').write_text(json.dumps({'modName':'PSMagnifier','keybinds':[{'id':'MagnifierToggle','desc':'Toggle magnifier','action':{'type':'CallFunction','form':PLUGIN+'|800','function':'ToggleMagnifier'}}]},indent=2)+'\n')
    builder.HERE=HERE;builder.PACKAGE=PACKAGE;builder.PLUGIN=PLUGIN;builder.SCRIPT=SCRIPT
    builder.QUEST='PSMagnifierControllerQuest'
    builder.compile_script(ROOT,Path(r'C:\_Fallout 4'),ROOT/'mods/Garden of Eden Papyrus Script Extender 23.8 - Perdition')
    make_quest()
    (PACKAGE/'meta.ini').write_text('[General]\nversion=0.1.0\nnotes=Perdition exact-instance magnifier controls. Requires F4SE, MCM and Garden of Eden 23.8.\n')
    print('Built',PLUGIN)

if __name__=='__main__':main()
