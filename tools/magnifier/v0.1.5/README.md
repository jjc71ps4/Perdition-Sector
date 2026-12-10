# Magnifier magazine preservation and loaded-optic rebuild 0.1.5

The user confirms toggling silently refills a partial magazine. The December 4
13:11-13:13 Papyrus log contains 24 -> 30 and 27 -> 30 transitions in the accepted
0.1.4 exact-instance re-equip path. Earlier 30 -> 30 checks did not cover this.
The user also reports wrong zoom and sight alignment after loading folded.

The controller now captures loaded ammo, ammo form and total ammo inventory
before changing the optic. A dedicated, short-lived InputEnableLayer blocks
firing/reloads, VATS, favorites, menus and activation during the refresh; movement
and looking remain available. All child-function return paths return to the
caller that deletes the layer. Load initialization also deletes a saved layer
and invalidates suspended old-session work.

After restoring the exact tracked weapon, PreserveMagazine removes only an
increase caused by the engine refresh. It checks the instance, equipped weapon,
ammo form, unchanged inventory total, input gate and session. A lower loaded
count or changed total is rejected; it never increases a magazine count or adds
inventory ammo. It verifies again after drawing and logs before/engine/after
counts and the unchanged total. Normal manual reloading remains outside this
transaction.

On load, a delayed bounded startup check identifies only a supported equipped
optic. It rebuilds that same inventory instance from its attachment records,
preserves its magazine, and synchronizes authored zoom through the accepted
bridge. This is the proposed correction for loaded folded-sight alignment and
zoom; its visual effect requires runtime confirmation. It never changes the
selected optic, and does not refresh unrelated weapons.

The native SideAimAni.dll, plugin/quest, MCM configuration and bindings are
unchanged from 0.1.4. No global FOV or camera-offset values are assigned. Only the
controller PEX/source and mod metadata are installed, with dated backups and
protected-file hashes. No new game or publication is part of this refinement.

Verification: compile with the installed Creation Kit compiler, independently
decompile with Champollion, then run verify_magazine.py. That harness exercises
the actual source guard with engine doubles (partial/empty/no-reserve states,
spent-round preservation, identity/session/input/ammo changes). It does not
simulate the engine equipment queue or prove the load-time alignment repair.

Runtime check after restarting: fire to 24 or another partial count, toggle both
ways repeatedly, and confirm loaded and total ammo remain unchanged. Check an
empty magazine, then verify ordinary reload and firing still work. Save with
the magnifier folded, load the save and check sight alignment and zoom before
pressing the toggle. Repeat with a raised magnifier. No runtime acceptance has
been claimed for this version.

Runtime result: rejected by the user for displaced/corrupted weapon parts.
See ../v0.1.6/regression_evidence.json; this version is not an accepted checkpoint.
