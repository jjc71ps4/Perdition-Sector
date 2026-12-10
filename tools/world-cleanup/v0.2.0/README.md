# Cambridge follow-up: shoreline bus and global Pulowski shelters 0.2.0

Status: desktop build completed and both modules installed successfully on
December 4, 2026. Nine cells / 309 native assets validated. User runtime testing
found two parent-controlled shelters that the script could not disable; the
specific correction is documented in ../v0.2.1. Bus visual acceptance is pending.

The user reports Cambridge static removals look good and performance is good.
Some unchanged static replacements are acceptable for now. That acceptance is
recorded under ../v0.1.0; it does not imply an exhaustive all-cell/collision test.

## Shoreline bus

The riverfront intact bus is Fallout4.esm:0B4568, Bus01Empty_Static, in exterior
cell (-2,-2), immediately south of the original Cambridge removal rectangle.
It is baked into its cell's XCRI. The isolated native rebuild covers its entire
nine-cell visibility group, center 0000E466, including geometry, collision and
previs. Only that bus reference is marked initially disabled. Other remaining
vehicles and modern replacements are retained.

The staged build incorporates current winning plugins and meshes, 220 material
variant safeguards and one alpha-sensitive exclusion. Native validation must
prove the bus is absent from XCRI/XPRI, preserve all other runtime REFR payloads
and non-optimization CELL fields, verify materials and all output asset/NIF
paths, and check source hashes. Asset overlap with the accepted Cambridge,
Concord, Lexington and North End repair manifests is rejected at installation.

## Preservation shelters

The audit finds 51 placed ordinary shelters: 42 active and 9 already deleted.
Active placements span the Commonwealth, Far Harbor and Nuka-World. Both the
ordinary shelter and the spawned encounter shelter base use PulowskShelterScript.
No shelter reference belongs to XCRI or XPRI, so their retirement does not need
CELL, combined-geometry or visibility edits.

A dedicated module overrides this existing script while preserving its four
property types/names and saved myLight variable. On init/load/activation it
blocks shelter interaction and disables the door, without creating a light or
starting the announcement. It disables only dedicated InteriorLight objects,
and clears/stops the ambient alias/scene only when that alias points to this
shelter. It does not stop DNMasterQuest or disable unrelated linked objects.
The hook also covers spawned shelters using the same script.

A start-enabled utility quest visits the 42 known active placements in bounded
six-reference batches after loading, handling existing saved instances and
their previously created lights. It finishes after that pass; there is no
permanent polling loop. Already deleted references are not reintroduced. No
actors, containers, quest stages, navmesh, meshes or animation files are edited.

Both scripts compile and independently decompile. Six checks exercise the actual
retirement helper with reference doubles and verify compiled layout, exact known
reference scope and absence of world records. Runtime shelter/collision/lighting
acceptance remains pending.

## Desktop build and installation

Close Fallout 4 and Mod Organizer, keep Steam open, then run:

    C:\workspace\PerditionCleanupBuild.cmd

Run it normally from the signed-in Windows desktop; no administrator launch is
needed. The helper performs the native precombine pass, material validation,
geometry merge, native visibility pass, final record/asset checks, and installation
of these two new MO2 modules:

- Perdition Preservation Shelter Removal - Test / PSPreservationRemoval.esp
- Perdition Shoreline Vehicle Cleanup - Test / PSShorelineCleanup.esp

It backs up the profile lists and latest save/co-save, protects existing saves,
INI files, MCM bindings, the working magnifier and original world/Cambridge
plugins, and verifies installed hashes. It then removes only hash-verified BA2
copies in this isolated build to recover about 9.2 GiB; original archives and
native output stay intact. The prior isolated builds are untouched.

run_state.json records the current step and any failure. installation.json is
created only after successful validation and deployment. Runtime acceptance is
not claimed by either marker. No GitHub publication or release-installer update
is part of this follow-up.
