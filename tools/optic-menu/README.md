# Magnifier workbench cleanup 0.1.0

The user requested that only the proven original MK18 EXPS3/G33 combination
remain available, including hiding unsupported combinations on other guns.

Retain both original OMODs (`MK18.esp:001F8A` raised and
`MK18_Deluxe.esp:000043` folded) and their two workbench recipes. They are two
states of the same accepted combination. The folded counterpart is required
by the existing exact-instance toggle.

Hide 17 unsupported optic entries: MK18 Black/FDE, MK18 Aimpoint T2/magnifier,
HK416 raised/folded, SCAR, MCX Unity raised/folded, M249/MK46 raised/folded,
and five laser-gun MK18 replacement scopes which use the G33 mesh under
generic names. Ordinary unmagnified sights and telescopic scopes remain.
Only the original MK18 pair has user runtime acceptance; this change does not
establish whether every other pair could be made functional in future.

## Changes

Remove only OMOD `MNAM` (workbench association) and `LNAM` (loose mod link)
from unsupported optics, and `CNAM` (created object link) from their 12 custom
COBJ recipes. Five vanilla laser-gun recipes remain untouched in Fallout4.esm;
the replacement OMODs lose their menu associations and loose links instead.
No record is deleted. Attachment points, DATA properties, models, filters,
form IDs and headers remain byte-identical. Existing saved weapon instances
are not migrated, removed or replaced. Removing LNAM also stops the hidden
variants from offering their loose mod as a workbench choice.

The script edits only the effective local ESP providers. No new plugin or
load-order change is required. Game masters, scripts, native bridge, MCM,
meshes, animations, save files and cleanup assets are not modified.

## Build, validation and installation

From `C:\Perdition Sector`:

```powershell
python Development\ModelWorkbench\MK18\OpticMenuCleanup\v0.1.0\cleanup_optic_menu.py build
python Development\ModelWorkbench\MK18\OpticMenuCleanup\v0.1.0\cleanup_optic_menu.py install
```

Build stages the changed ESPs under `package`, verifies the full record set,
all headers and every field difference, then independently reparses the
staged files. Installation requires Fallout 4, Mod Organizer and editors to
be closed, verified by process inspection. It guards source hashes, creates
dated full ESP backups, writes atomically and verifies all installed files,
four retained working records and the protected files. Failure rolls back
already installed files. See `manifest.json` and `installation.json`.

This is record validation, not an in-game workbench test. On the next launch,
check the original MK18 optic in a workbench, confirm unsupported variants
are absent, then verify the accepted toggle with a partially used magazine.
An already attached unsupported optic may still be shown as the current
attachment; saved inventory is deliberately preserved.

## Restore

With the game, Mod Organizer and editors closed:

```powershell
python Development\ModelWorkbench\MK18\OpticMenuCleanup\v0.1.0\cleanup_optic_menu.py restore
```

Restoration checks that no patched ESP changed since installation before
restoring the verified originals. It refuses to overwrite subsequent work.

No GitHub publication or installer release is included.
