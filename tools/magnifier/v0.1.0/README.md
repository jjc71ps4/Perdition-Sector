# Magnifier controls 0.1.0

Installed locally in FO4ME as **Perdition Magnifier Toggle - Test**.

With a supported magnifier installed, aim and scroll up to raise it or scroll
down to fold it away. F8 toggles with the weapon drawn. Settings are under
**Perdition - Magnifier** in MCM. Restart the game before testing.

Supported existing attachment pairs:

| Weapon attachment | Raised | Folded |
| --- | --- | --- |
| Original MK18 EXPS3 magnifier | MK18.esp:001F8A | MK18_Deluxe.esp:000043 |
| HK416 EXPS3 / G33 | HuK_HK416.esp:00CE86 | HuK_HK416.esp:00D621 |

The new black/tan MK18 Armory Project G33 variants have no folded mesh in this
build and are not included. Installing a normal EXPS sight does not grant a
magnifier. Other weapons carrying either exact paired OMOD use the same control.

The utility quest changes the equipped inventory instance, with no drop/re-add,
equip-by-base, ammunition writes, or loose-mod grants. It blocks during firing,
reloads, menus and holstering; repeated wheel events request a state rather than
alternating back and forth. It verifies unrelated attachments after each swap
and attempts to restore the previous mods if the resulting set is incompatible.

Compilation, independent PEX decompilation, the real paired attachment points,
quest VMAD and SEQ, and MCM structure passed validation. In-game behavior is
unverified. Check both states, zoom and model refresh, loaded rounds, custom
names, legendary effects and other attachments; also test two MK18s in inventory,
reload blocking, save/load, side aim and flashlight. The Papyrus handler observes
wheel events without consuming the game's camera input; F8 is available if a
wheel conflict appears. Any abrupt refresh/ADS interruption still needs feedback.

Disable the mod and its plugin in MO2 to stop controls. Existing attached state
uses the original mods and meshes, so this does not depend on new weapon forms.
Profile backups, validation and installation receipts are retained here.

No GitHub publication or installer update has been made for this candidate.
