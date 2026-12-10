# Magnifier controls 0.1.1

Installed in the existing **Perdition Magnifier Toggle - Test** mod after the
user confirmed Fallout 4 was closed. Compilation and independent decompilation
passed. Installation verified 89 protected files unchanged, including player
saves, profile/order files and the user's MCM keybindings. See `installation.json`
and `validation.json`; the previous three changed files are retained in Backups.

The player's December 4 save has the supported original MK18 EXPS3 magnifier.
The controller was initialized, but its default F8 registration used 66 (the
Fallout 4 B key) instead of VK_F8 119. The user's custom Up-arrow binding then
produced successful raised/folded OMOD swaps in Papyrus. Switching to the pistol
and back displayed the folded mesh, confirming the equipped model was stale.

This revision corrects F8 and refreshes the exact inventory instance after
changing its optic. It tracks that instance by its Garden of Eden handle,
unequips it, rebuilds its data while unequipped, resolves the handle again,
then equips that same instance and restores its drawn state and equip lock.
Another weapon selected during the refresh takes precedence. It never drops,
removes or re-adds an inventory item, equips by base form, or writes ammunition.
The refresh can briefly interrupt aiming/drawing.

The existing quest, plugin, SEQ, attachment pairs, meshes, MCM configuration and
the user's custom Up-arrow binding are retained. Reloading and firing still
block the toggle. The new log distinguishes F8/custom input and reports the
exact-instance refresh result plus read-only magazine counts.

Build: `python build_toggle.py`. Compilation and independent decompilation are
required before installation. Install only the changed script/source/meta files,
with backups, while the game is closed. Do not edit player saves.

Runtime testing of this revision is pending. Restart the game, load the same
save, draw the MK18 and test F8 or the user's Up-arrow binding in both states.
The folded mesh should now appear without manually changing weapons. Check
magazine ammunition, other attachments, side aim, flashlight and duplicate MK18s.
The newer black/tan Armory magnifiers still have no folded mesh and are outside
the existing supported pairs. Cambridge files are not part of this revision.
