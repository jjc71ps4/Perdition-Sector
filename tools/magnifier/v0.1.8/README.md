# Magnifier magazine correction readiness 0.1.8

The user confirms 0.1.7 resolved the original/default ADS distance. Its 15:10:04
runtime log still shows a magazine changing 26 -> 30 and the native correction
being rejected. The Papyrus identity/total/firing checks passed; the rejection
occurred inside the native bridge.

The ammo path required exactly one equipped entry. The installed Garden ammo
getter iterates a nonempty equipped array, and the already-working native zoom
path also permits additional entries. The new ammo check accepts a nonempty
array while retaining all checks on the actual first/current gun: weapon type,
private gun instance, exact Side Aim current-instance match, nonnull ammo data,
and atomic expected-count comparison. Additional entries are not written.
The actual equipped-entry count in the failed runtime was not read; transient
current-instance readiness is another possible source of the rejection.

The controller now retries a rejected correction up to four times, with three
maximum 0.05-second waits. Every attempt repeats the exact-instance/ammo/total/
firing/session checks. A shot, reload, lower loaded count, changed inventory total
or new save stops the retry. The native write can only decrease an unchanged
expected loaded count; it never writes inventory ammunition.

Native code changes are exactly two bytes in the previously tested ammo guard
(count == 1 becomes count > 0); all camera constants are identical. Authored
zoom, original eye-relief, load synchronization and exact-instance selection
functions are source-identical to 0.1.7. No combat-input layer, animation/mesh
edit, extra equipment rebuild or new global camera setting is introduced.

Verification: Creation Kit compile, independent Champollion decompilation,
twelve actual-native-byte checks and eight combined source/native checks pass.
These cover extra equipped entries without changing their data, transient
readiness, bounded failures, partial/empty magazines, racing shots and retained
camera behavior. retained_behavior_checks.json records the narrow source/native
diff. These offline checks alone do not establish the magazine result in-game.

Install after Fallout 4 closes; four files are backed up and replaced. Original
mods, assets, profile, bindings and saves remain protected. No new game,
publication or installer release is included.

Runtime check: restart, fire to 26 (or another known partial count), release the
trigger and toggle both directions. Loaded ammo should stay at that count and
total ammo should be unchanged. Check normal firing and manual reloading after
the toggles. The log must show magazine preserved=True with before=26,
engine refresh=30, after=26 (or the actual chosen count), rather than only full
30 -> 30 magazines. Runtime acceptance remains pending.
