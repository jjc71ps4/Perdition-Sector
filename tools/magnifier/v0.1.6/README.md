# Magnifier model regression correction 0.1.6

The user rejected 0.1.5: weapon parts became displaced after toggling. That run
logged full magazines throughout (30 -> 30); its magazine setter branch did not
run. The screenshot shows a weapon/animation-state failure. It does not prove
which of the two new interventions caused it: the combat-input layer or the
automatic startup equipment rebuild. Both interventions are removed here.

The toggle again performs the accepted 0.1.4 equipment call sequence: exact
instance unequip, inventory-data update, exact instance equip, draw. It never
disables fighting or other player controls. The old SwitchInput field is retained
only to delete a layer that a 0.1.5 save might contain; no new layer is created.
Load synchronization only reapplies the equipped optic's authored zoom. It never
rebuilds equipment or changes attachments. The earlier loaded folded-sight
alignment issue remains unverified and is not declared fixed by this version.

Ammo is captured before OMOD mutation. After the weapon restores, Papyrus checks
the tracked instance, base, ammo type, total inventory count, session and firing/
reload state. It reads the engine's current magazine count before checking the
total. It requests correction only if that count increased and total ammo did
not change.

The native bridge has a private request family 0x20EEEDDD (EEE=expected count,
DDD=desired count, each 12 bits). It validates player/process/equipped-entry,
gun type, private instance and Side Aim's current instance. It then executes
`lock cmpxchg` on the equipped ammo-data loaded-count field. Desired must be
strictly lower than expected. A shot changing the count between the Papyrus
checks and this instruction makes the comparison fail; a shot after correction
spends a round from the preserved magazine. No inventory ammo or animation data
is written. Papyrus re-reads the count and total and logs the result.

The ammo-data layout is bound to the exact installed Garden DLL hash and the
accepted Fallout 4/Side Aim baseline. ammo_layout_reference.txt records the
installed getter/setter disassembly: equipped entry +0x20 points to ammo data;
both getter and setter use the 32-bit count at +0x18. Garden's own setter writes
that field without changing inventory ammo. The source Garden DLL is untouched.

The existing zoom requests, canted-mode behavior, original sections, imports,
exports, relocations, unwind metadata and earlier startup repair are retained.
The added native code remains a leaf using volatile registers, RX code and R-only
constants. No process injection or external game-process access is performed.

Verification: Creation Kit compile and independent Champollion decompilation.
Nine isolated actual-native-byte checks include the existing zoom/PE checks,
six valid decreases, twenty ammo rejections, and fourteen zoom guards. Five
combined source-helper/native checks cover partial/empty/no-reserve magazines,
spent-round preservation, changed identity/inventory/session and a shot racing
the native call. A regression check compares the equipment-call sequence with
0.1.4 and prohibits new combat-input layers and startup equipment rebuilds.
These offline checks do not establish visible weapon stability in Fallout 4.

Install only after the game is closed. Four files change: controller PEX/source,
native bridge and mod metadata. The installer backs them up and verifies saves,
bindings, profile, native originals and Cambridge/world files. No meshes,
animations, plugin records, installer release or publication are changed.

Runtime check: restart the game, load the same save, toggle both directions and
check that the whole weapon draws and animates correctly. Fire to a partial
magazine, toggle repeatedly, check loaded/total counts and verify normal firing
and manual reload. Runtime acceptance for 0.1.6 remains pending.
