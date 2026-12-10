# Magnifier controls 0.1.2

Fixes the 0.1.1 refresh regression reported December 4. Papyrus logged
`exact-instance unequip failed` and returned before reequip while the player
observed the weapon disappear. The native UnequipNthItem boolean therefore
cannot establish that no equipment change occurred.

The refresh now treats unequip/equip return values as diagnostics. It always
issues the matching exact-instance reequip after rebuilding the data, resolves
the item handle again, and verifies that the tracked instance and its base
weapon are actually equipped. It allows up to four bounded restoration attempts.
A positively identified different equipped weapon takes precedence, including
another instance of the same base weapon; unarmed fallbacks do not cancel
restoration. If restoration cannot be verified, the controls pause for the
session and provide an inventory-equip recovery message.

Retains the F8 virtual-key correction and the player's custom Up-arrow binding.
No save edits, inventory drop/remove/re-add, base-form equip, ammunition writes,
world changes or Cambridge changes. The prior three changed files are backed up.

Compilation and independent decompilation passed. Runtime verification remains
pending. Restart, load the same save, equip the MK18 once if the failed prior
test left it unequipped, then test both optic states with Up-arrow or F8.
Verify the model, loaded ammunition, other attachments and duplicate weapons.
The native-call booleans and observed equipment state are logged separately.

Build: `python build_toggle.py`. Install: `python install_update.py` after
independent decompilation and verifying the game is closed. Receipts:
`validation.json` and `installation.json`.
