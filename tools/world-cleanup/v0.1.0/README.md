# Automated Cambridge vehicle cleanup 0.1.0

The candidate is installed and enabled in FO4ME as **Perdition Cambridge Vehicle
Cleanup - Test**. Native validation passed for 81 cells, 112 removed references,
888 material-variant references and 3,811 generated geometry/visibility assets.
The user reports successful static removals and good performance in Cambridge;
this is broad visual/performance acceptance, not an exhaustive collision audit.
The missed shoreline bus and global shelters are tracked in ../v0.2.0. Disabling
this mod and PSCambridgeCleanup.esp restores the previous local world setup.

This tooling identifies static automotive scenery by its original base-record
class and model family, resolves the effective MO2 load order, and explicitly
excludes the 75 bases overridden by KB47 Modern Vehicles. Bus shelters, cranes,
construction machinery, garage carts, truck trailers and ordinary props are
outside this pass. Persistent, linked, owned and scripted references are held
for review; they are listed in `cambridge_plan.json`.

Follow-up asset inspection found that KB47 also supplies loose replacement
meshes for the selected static models. These differ from vanilla; examples
include a modern bus and a Jeep. Older baked precombined geometry can therefore
keep the original Fallout models visible despite the replacements. This
candidate implements the user's requested removal of ordinary static vehicles;
it preserves the separate dynamic vehicle bases. A modernization variant would
instead retain the static references and rebuild their replacement geometry.

The first plan selects 112 ordinary static car, truck, van, bus and wreck
references across the Cambridge streets around College Square, the police
station, CIT, Kendall, the crater, Monsignor Plaza and the construction site.
The exact Commonwealth cell rectangle is documented in the plan. It requires
81 cells across nine visibility groups, including bordering cells needed for
consistent visibility. The readable reference inventory is
`cambridge_removals.csv`. Existing world removals are retained.

The removal patch marks only the selected references initially disabled; it
does not delete records or modify the original World plugin. Separate CK inputs
copy the current winners and apply material-swap/transparency build safeguards.
The native editor regenerates combined geometry, collision and visibility.
Validation must exclude the selected references from XCRI/XPRI, check all asset
paths and NIF roots, preserve non-optimization CELL data, retain KB47 bases and
the original reference payloads, and verify source hashes before installation.

Workflow:

1. `audit_build.py` inventories optics and broad vehicle candidates.
2. `plan_cambridge.py` produces the conservative static-only removal plan.
3. `stage_cleanup.py` builds the isolated CK tree recorded in `build_location.txt`.
4. Run that tree's CreationKit.exe with
   `-GeneratePrecombined:PSCambridgeCleanup.esp filtered all`.
5. `cleanup_pipeline.py materials`, then `cleanup_pipeline.py merge`.
6. Run CreationKit.exe with
   `-GeneratePreVisData:PSCambridgeVisBuild.esp filtered all`.
7. `cleanup_pipeline.py finish` validates and packages the candidate.
8. `install_cleanup.py` installs only after those validations pass.

Creation Kit must run in the signed-in desktop Steam session. The restricted
command executor could not initialize Steam (exit 53); launching the native
shortcut through desktop Explorer succeeded. No authentication workaround or
change to the installed game/editor is involved.

The full removal inventory and build pipeline are reusable for later regions;
each region requires an explicit boundary and its own native rebuild. Do not
install either seed ESP before a successful final manifest is produced. A
validated build still requires in-game visual, collision and performance checks.
No GitHub publication or installer update has been made for this candidate.

Copied BA2 inputs were removed from the temporary build after validation to
recover disk space. The original source archives were verified and retained.
`manage_build_inputs.py restore` can recover those exact inputs if their source
hashes still match; generated output, seeds, logs and receipts remain available.
