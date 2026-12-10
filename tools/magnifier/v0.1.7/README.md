# Restore original MK18 ADS camera distance 0.1.7

The user confirms 0.1.6 resolved the corrupted weapon model, but folded ADS is
too far behind the sight: the stock/buffer tube is visible. This version targets
that distance without changing meshes, animation poses, equipment refresh or
the atomic ammunition correction. Partial-magazine runtime acceptance is not
inferred from the 0.1.6 run, which logged full magazines only.

The original MK18 ZOOM record has Camera Offset.Y = 0. The raised G33 optic adds
-15; the folded optic has no Y modifier and inherits the original zero value.
The previous compatibility bridge synchronized only FOV. It did not clear the
normal and saved camera-distance caches when folding. A retained -15 explains
the reported view from too far behind the EXPS sight; the live value has not
been inspected, so this remains a diagnosis requiring visual confirmation.

generate_zoom_lookup.py resolves the winning weapon WZMD -> ZOOM GNAM and the
two optic OMOD records, asserts these original distances and records source
hashes in eye_relief_sources.json. GNAM layout is documented in the upstream
TES5Edit/TES5Edit Core/wbDefinitionsFO4.pas: FOV, overlay, imagespace, camera Vec3.
The chosen values are recovered from the user's original records, not selected
by visually tuning the screenshot. Existing authored zoom remains unchanged.

Two private native requests restore just the longitudinal camera offset:
200000 = original folded 0; 200001 = original raised -15. They share the existing
private gun/zoom-instance, current-instance and side-state guards. In normal
aim, they update live zoomData camera Y, Side Aim's normal/active Y caches, and
the original saved snapshot Y. In canted aim, only the normal/saved Y values
change; active canted camera Y remains untouched. Camera X/Z, FOV and all weapon/
animation/ammunition fields remain unchanged by these new requests.

Papyrus selects these requests only after verifying the exact equipped optic
and applying its authored zoom. Startup uses this same path without any
equipment rebuild or input layer. Other optics/weapon types retain 0.1.6's
behavior. The old SwitchInput variable remains cleanup-only for older saves.

Verification: Creation Kit compile, independent Champollion decompilation,
eleven isolated actual-native-byte tests (including repeated folded/raised Y
changes, write boundaries, active canted-view preservation and invalid/shared
targets), plus the five retained combined magazine-helper/native checks. The
existing equipment-call sequence is checked against the working 0.1.4 path.
These tests do not establish the visible pose in Fallout 4.

Only four files are replaced with dated backups: controller PEX/source,
SideAimAni.dll override and mod metadata. Original native plugins, plugin
records, meshes, animations, saves, profile and MCM bindings stay intact. No
publication or installer release is part of this correction.

Runtime check after restarting: toggle to folded, aim and check the original
closer EXPS view without the exposed stock/buffer tube; toggle raised and check
G33 alignment/zoom. Save folded, load and check the distance before toggling.
Repeat the partial-magazine check. Acceptance is pending.
