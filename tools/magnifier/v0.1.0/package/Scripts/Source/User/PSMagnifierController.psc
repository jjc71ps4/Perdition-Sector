Scriptname PSMagnifierController extends Quest
; Exact inventory-instance changes through the installed Garden of Eden API.
; No base-weapon edits, drop/re-add cycle, loose-mod grants, or equip-by-base.

ObjectMod[] RaisedMods
ObjectMod[] FoldedMods
int ToggleKey = -1
bool Ready = false
bool Busy = false
float LastSwitch = -10.0

Event OnInit()
    StartTimer(1.0, 100)
EndEvent

Event OnQuestInit()
    StartTimer(1.0, 100)
EndEvent

Event Actor.OnPlayerLoadGame(Actor akSender)
    StartTimer(0.25, 100)
EndEvent

Event OnTimer(int aiTimerID)
    if aiTimerID == 100
        Initialize()
    endif
EndEvent

Function Initialize()
    Actor player = Game.GetPlayer()
    if !player || !player.Is3DLoaded()
        StartTimer(1.0, 100)
        return
    endif
    RegisterForRemoteEvent(player, "OnPlayerLoadGame")
    Ready = false
    Busy = false
    LastSwitch = -10.0
    UnregisterForKey(264)
    UnregisterForKey(265)
    if ToggleKey >= 0
        UnregisterForKey(ToggleKey)
        ToggleKey = -1
    endif
    if F4SE.GetPluginVersion("GardenOfEdenPapyrusScriptExtender") < 0
        Debug.Trace("PSMagnifier: Garden of Eden missing; controls inactive.")
        return
    endif
    if GardenOfEden.GetVersionRelease() < 238
        Debug.Trace("PSMagnifier: Garden of Eden 23.8 required; controls inactive.")
        return
    endif
    RaisedMods = new ObjectMod[0]
    FoldedMods = new ObjectMod[0]
    AddPair(Game.GetFormFromFile(0x001F8A, "MK18.esp") as ObjectMod, Game.GetFormFromFile(0x000043, "MK18_Deluxe.esp") as ObjectMod)
    AddPair(Game.GetFormFromFile(0x00CE86, "HuK_HK416.esp") as ObjectMod, Game.GetFormFromFile(0x00D621, "HuK_HK416.esp") as ObjectMod)
    Ready = RaisedMods.Length > 0
    RegisterForExternalEvent("OnMCMSettingChange|PSMagnifier", "OnSettingsChanged")
    ApplySettings()
    Debug.Trace("PSMagnifier: ready; pairs=" + RaisedMods.Length)
EndFunction

; Allows another compatibility quest to register a validated attachment pair.
Function AddPair(ObjectMod raised, ObjectMod folded)
    if !raised || !folded || raised == folded
        return
    endif
    if RaisedMods.Find(raised) < 0 && FoldedMods.Find(folded) < 0
        RaisedMods.Add(raised)
        FoldedMods.Add(folded)
    endif
EndFunction

Function ApplySettings()
    UnregisterForKey(264)
    UnregisterForKey(265)
    if ToggleKey >= 0
        UnregisterForKey(ToggleKey)
        ToggleKey = -1
    endif
    if !Ready || !MCM.GetModSettingBool("PSMagnifier", "bEnabled:General")
        return
    endif
    if MCM.GetModSettingBool("PSMagnifier", "bWheel:General")
        RegisterForKey(264) ; mouse wheel up
        RegisterForKey(265) ; mouse wheel down
    endif
    if MCM.GetModSettingBool("PSMagnifier", "bF8:General")
        ToggleKey = 66
        RegisterForKey(ToggleKey)
    endif
EndFunction

Function ToggleMagnifier()
    RequestState(-1)
EndFunction

Function OnSettingsChanged(string modName, string id)
    ApplySettings()
EndFunction

bool Function CanSwitch(Actor player)
    if !Ready || !player || Utility.IsInMenuMode()
        return false
    endif
    if player.IsDead() || player.IsBleedingOut() || !player.Is3DLoaded() || !player.IsWeaponDrawn()
        return false
    endif
    if GardenOfEden.IsReloadingWeapon(player) || GardenOfEden.IsFiringWeapon(player)
        return false
    endif
    if UI.IsMenuOpen("Console") || UI.IsMenuOpen("LoadingMenu") || UI.IsMenuOpen("MainMenu") || UI.IsMenuOpen("PipboyMenu")
        return false
    endif
    if UI.IsMenuOpen("DialogueMenu") || UI.IsMenuOpen("VATSMenu") || UI.IsMenuOpen("WorkshopMenu") || UI.IsMenuOpen("ContainerMenu") || UI.IsMenuOpen("BarterMenu")
        return false
    endif
    return true
EndFunction

Event OnKeyDown(int keyCode)
    if keyCode == 264
        if Game.GetPlayer().IsInIronSights()
            RequestState(1)
        endif
    elseif keyCode == 265
        if Game.GetPlayer().IsInIronSights()
            RequestState(0)
        endif
    elseif keyCode == ToggleKey && ToggleKey >= 0
        RequestState(-1)
    endif
EndEvent

; desired: 1 raised, 0 folded, -1 toggle. Wheel input is idempotent.
Function RequestState(int desired)
    Actor player = Game.GetPlayer()
    if Busy || !CanSwitch(player) || !MCM.GetModSettingBool("PSMagnifier", "bEnabled:General")
        return
    endif
    float now = Utility.GetCurrentRealTime()
    if now - LastSwitch < 0.35
        return
    endif
    Busy = true
    SwitchEquipped(player, desired)
    Busy = false
EndFunction

Function SwitchEquipped(Actor player, int desired)
    Weapon weaponBase = player.GetEquippedWeapon()
    if !weaponBase
        return
    endif
    int[] equipped = GardenOfEden.GetEquippedItemIndexes(player)
    int itemIndex = -1
    int matches = 0
    int i = 0
    while i < equipped.Length
        if GardenOfEden.GetNthItemFormID(player, equipped[i]) == weaponBase.GetFormID()
            itemIndex = equipped[i]
            matches += 1
        endif
        i += 1
    endwhile
    if matches != 1 || itemIndex < 1
        return
    endif
    ObjectMod[] before = GardenOfEden2.GetNthItemMods(player, itemIndex)
    ObjectMod oldMod = None
    ObjectMod newMod = None
    int pairMatches = 0
    i = 0
    while i < RaisedMods.Length
        if before.Find(RaisedMods[i]) >= 0
            pairMatches += 1
            oldMod = RaisedMods[i]
            if desired != 1
                newMod = FoldedMods[i]
            endif
        elseif before.Find(FoldedMods[i]) >= 0
            pairMatches += 1
            oldMod = FoldedMods[i]
            if desired != 0
                newMod = RaisedMods[i]
            endif
        endif
        i += 1
    endwhile
    if pairMatches != 1 || !newMod
        return
    endif
    ; Recheck after native queries. Never act on a stale inventory selection.
    if !CanSwitch(player) || player.GetEquippedWeapon() != weaponBase || GardenOfEden.GetNthItemIsEquipped(player, itemIndex) != 1
        return
    endif
    int handle = GardenOfEden3.GetNthItemHandle(player, itemIndex)
    ; Delay instant application to retain the exact instance and equipment state.
    ; Explicitly replace just the optic; do not invalidate unrelated mods.
    int removed = GardenOfEden2.RemoveModFromNthItem(player, itemIndex, oldMod, 0, false)
    if removed != 1
        Debug.Trace("PSMagnifier: remove failed; result=" + removed)
        return
    endif
    int result = GardenOfEden2.AttachModToNthItem(player, itemIndex, newMod, 0, 0, false, false)
    if result != 1
        GardenOfEden2.AttachModToNthItem(player, itemIndex, oldMod, 0, 0, false, false)
        GardenOfEden3.UpdateInventoryItemData(player, itemIndex)
        GardenOfEden.HandleItemEquip(player)
        Debug.Trace("PSMagnifier: attach failed; result=" + result)
        return
    endif
    GardenOfEden3:InventoryItemHandle live = GardenOfEden3.GetItemByHandle(handle)
    if live.owner != player || live.itemindex < 1
        Debug.Trace("PSMagnifier: instance handle lost after attach.")
        return
    endif
    ObjectMod[] after = GardenOfEden2.GetNthItemMods(player, live.itemindex)
    bool valid = after.Find(newMod) >= 0 && after.Find(oldMod) < 0
    i = 0
    while i < before.Length
        if before[i] != oldMod && after.Find(before[i]) < 0
            valid = false
        endif
        i += 1
    endwhile
    if !valid
        ; Restore the previous optic and any unexpected invalidated attachment.
        GardenOfEden2.RemoveModFromNthItem(player, live.itemindex, newMod, 0, false)
        GardenOfEden2.AttachModToNthItem(player, live.itemindex, oldMod, 0, 0, false, false)
        i = 0
        while i < before.Length
            if GardenOfEden.GetNthItemHasMod(player, live.itemindex, before[i]) != 1
                GardenOfEden2.AttachModToNthItem(player, live.itemindex, before[i], 0, 0, false, false)
            endif
            i += 1
        endwhile
        Debug.Trace("PSMagnifier: incompatible attachment change; restored prior mods.")
    endif
    GardenOfEden3.UpdateInventoryItemData(player, live.itemindex)
    GardenOfEden.HandleItemEquip(player)
    ; Never write ammo counts: a shot arriving during the switch must stay spent.
    LastSwitch = Utility.GetCurrentRealTime()
    if valid
        Debug.Trace("PSMagnifier: switched " + oldMod + " -> " + newMod)
    endif
EndFunction
