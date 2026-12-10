# Cambridge parent-controlled shelter correction 0.2.1

Installed December 5, 2026 after app-closure confirmation. Four installed files
and profile entries verified; 4,222 protected files unchanged. Runtime check pending.

The 0.2.0 build did finish and install: native geometry/collision/previs passed
for the shoreline bus's nine-cell group (309 assets), and both cleanup modules
are enabled. The user's two surviving shelters are not a deployment failure.

The Papyrus log identifies Fallout4.esm:2392F8 and :2392F9 and explicitly reports
that an object with an enable-state parent cannot be disabled individually.
Both use parent Fallout4.esm:187965. The 0.2.0 audit recorded these links but the
retirement path did not account for that engine restriction.

PSShelterParentFix.esp overrides only these two door references. It removes their
XESP enable-parent links and sets Initially Disabled, preserving their other
fields. It does not override or disable their shared parent or any other child.
The supporting CELL and WRLD container payloads are byte-identical to their
current winners, including all precombine/previs fields. The doors belong to
neither XCRI nor XPRI. No geometry, collision, visibility or animation assets are
changed, and no native editor rebuild is required.

The existing helper ESP/SEQ and PulowskShelterScript are unchanged. Its bounded
maintenance quest now verifies IsDisabled after a short settling delay and logs
the references still active and the remaining count, instead of reporting
completion solely because all attempts were issued.

Verification: maintenance script compiled with Creation Kit and independently
decompiled with Champollion. The six prior shelter helper/layout checks pass.
Three additional checks prove exact two-reference scope, preserved non-parent
fields, untouched parent, identical CELL/WRLD payloads, coverage of both known
parent cases and the compiled verification path. Runtime acceptance is pending.

Installation updates four files in the existing shelter mod, enables the new
parent-fix plugin last, and backs up both profile lists, previous files and the
latest save/co-save. It protects all existing Cambridge/shoreline assets, the
working magnifier, original world plugin, settings and saves. Fallout 4 and Mod
Organizer must be closed for the profile/script update. No publication or
release-installer change is included.

After restarting, load the same save and revisit both shelters. The log should
no longer report the enable-parent error for these references, and should report
active remaining=0 for the known-reference verification pass.
