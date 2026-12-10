"""Compile the 0.1.1 script while retaining the original quest, SEQ and MCM."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PACKAGE = HERE/'package'
SCRIPT = 'PSMagnifierController'
PLUGIN = 'Perdition Magnifier Toggle.esp'
sys.path.insert(0, str(ROOT/'Development/MomentaryFlashlight/v0.1.0'))
import build_flashlight as builder

def main():
    from generate_zoom_lookup import main as generate
    generate()
    builder.HERE = HERE
    builder.PACKAGE = PACKAGE
    builder.SCRIPT = SCRIPT
    builder.PLUGIN = PLUGIN
    builder.compile_script(ROOT, Path(r'C:\_Fallout 4'),
                           ROOT/'mods/Garden of Eden Papyrus Script Extender 23.8 - Perdition')

if __name__ == '__main__':
    main()
