# Magnifier zoom compatibility 0.1.3

The 0.1.2 raised/folded mesh and exact-instance restoration are user-confirmed.
The 09:43 and 09:49 logs repeatedly show actual equipment restoration with loaded
ammo 30 -> 30. That restoration function is retained byte-for-byte as source.

The user reports ADS zoom stays at whichever optic state was loaded initially,
even after re-aiming. Winning MK18 OMOD records contain FOV multipliers 4.5 raised
and 1.2 folded; HK416 values are 3.0 and 1.25. The values are already different.

Native inspection of the installed Side Aim 1.6.0 binary shows it saves normal
FOV at RVA 0x94530 and restores that value to weapon zoomData.FOV on unequip
(0x9054/0x905C). Equipment initialization captures that cached value again.
The standalone model rebuild did not synchronize this cache.

This candidate adds a 293-byte leaf/tail-call bridge to the accepted, hash-bound
Side Aim startup override. Existing ChangeZoomData arguments retain the exact
accepted startup path. Private requests 100500..110000 update the live current
weapon's private zoom and both saved/current normal-aim caches. Active canted
zoom is retained; exiting canted aim uses the new normal zoom. Camera offsets,
ammo, inventory, weapon stats, base records and global camera INIs are untouched.
Shared base-form instance/zoom pointers and stale Side Aim pointers are rejected.

Papyrus reads FOV from the winning optic's GetPropertyModifiers() (target 49,
Set operation), verifies the tracked equipped instance still has that optic,
then calls the bridge. It does not hardcode or increase zoom strengths. This
is standard whole-view ADS zoom, not a new lens-only rendering implementation.

The original Side Aim and accepted New Game native files remain underneath the
separate magnifier mod override. The existing quest, MCM files, keys and paired
meshes remain. Restart the game to load the new DLL. Toggle both ways and verify
the aimed scene changes zoom; also test canted aim and loaded ammo. Runtime
acceptance is pending, despite the isolated native checks passing.

Build and checks: `python build_zoom_bridge.py`, `python verify_zoom_bridge.py`,
`python build_toggle.py`, then independently decompile the PEX with Champollion.
The native tests execute the actual new machine code against isolated objects:
ordinary native routing/ABI, repeated zoom changes, canted zoom, fourteen invalid
or shared-target guards, unchanged original sections/imports/exports/startup code,
and read-only/executable section permissions. They do not access a game process.

Install with `python install_update.py` after verifying the game is closed.
Receipts and rollback copies are in this directory. No save edits, Cambridge
changes, publication or installer update are included.
