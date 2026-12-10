# Magnifier zoom-reader correction 0.1.4

The 10:04 log establishes that 0.1.3 never reached its native zoom bridge:
`unsupported authored zoom=0` preceded `live zoom applied=False` in both states.
The working model/instance restoration and unchanged 30-round magazine remain
confirmed. No conclusion about the bridge's in-game effect follows from that run.

The F4SE ObjectMod GetPropertyModifiers implementation initializes float values
to zero and its outer switch does not handle Set-Float (although its nested
switch names that operation). These optic records use Set-Float, explaining
the returned zero. Reference: ianpatt/f4se, f4se/PapyrusObjectMod.cpp.

The build now reads the actual winning plugin DATA records directly, checks
exactly one Set-Float target 49 and a valid range, and generates a small lookup
for the four supported optic OMODs. It records the source plugin/data hashes in
optic_zoom_sources.json. Current values are MK18 raised 4.5/folded 1.2 and HK416
raised 3.0/folded 1.25. These are authored FOV multipliers, not new balance values.

The compiled controller uses that lookup; GetPropertyModifiers is absent from
its decompilation. Before every native call it logs the selected value/request.
The native bridge DLL is byte-identical to 0.1.3; its six isolated machine-code
tests still apply. The original Side Aim/startup and working restoration code,
MCM keys, saves, world and Cambridge files remain intact.

Only the controller PEX/source and magnifier metadata are replaced, with backups.
User confirmed the original MK18 is working on December 4, 2026. The 10:13
runtime log records repeated synchronization to 4.5 and 1.2 with
`live zoom applied=True`, verified weapon restoration and loaded ammo staying
30 -> 30. Mesh switching and real aimed zoom in both directions are accepted;
see user_acceptance.json. Other weapon and canted aim runtime acceptance is not
implied by this test.

Build: python build_toggle.py (includes generation). Independently decompile
with Champollion, then python install_update.py after the game is closed.
No new game, publication or installer update is part of this correction.
