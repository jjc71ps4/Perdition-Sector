Scriptname PSMagnifierController extends Quest
; Exact inventory-instance changes through the installed Garden of Eden API.
; No base-weapon edits, drop/re-add cycle, loose-mod grants, or equip-by-base.

ObjectMod[] RaisedMods
ObjectMod[] FoldedMods
int ToggleKey = -1
bool Ready = false
bool Busy = false
float LastSwitch = -10.0
; Cleanup-only compatibility field for saves made with 0.1.5. Never created here.
InputEnableLayer SwitchInput
int Session = 0
int LoadRetries = 0

Event OnInit()
    StartTimer(1.0, 100)
EndEvent

Event OnQuestInit()
    StartTimer(1.0, 100)
EndEvent

Event Actor.OnPlayerLoadGame(Actor akSender)
    ; Invalidate a suspended old-save transaction before any startup timer runs.
    Session += 1
    Ready = false
    CancelTimer(101)
    if SwitchInput
        SwitchInput.Delete()
        SwitchInput = None
    endif
    StartTimer(0.25, 100)
EndEvent

Event OnTimer(int aiTimerID)
    if aiTimerID == 100
        Initialize()
    elseif aiTimerID == 101
        RefreshLoadedOptic()
    endif
EndEvent

Function Initialize()
    Actor player = Game.GetPlayer()
    if !player || !player.Is3DLoaded()
        StartTimer(1.0, 100)
        return
    endif
    RegisterForRemoteEvent(player, "OnPlayerLoadGame")
    Session += 1
    if SwitchInput
        SwitchInput.Delete()
        SwitchInput = None
    endif
    CancelTimer(101)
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
    LoadRetries = 0
    StartTimer(0.75, 101)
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
        ; Fallout 4 keyboard events use virtual-key values: VK_F8 = 0x77.
        ToggleKey = 119
        RegisterForKey(ToggleKey)
    endif
EndFunction

Function ToggleMagnifier()
    Debug.Trace("PSMagnifier: custom toggle input received.")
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
        Debug.Trace("PSMagnifier: F8 input received.")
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
    int generation = Session
    SwitchEquipped(player, desired, generation)
    if generation == Session
        Busy = false
    endif
EndFunction

Function SwitchEquipped(Actor player, int desired, int generation)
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
    if generation != Session || !CanSwitch(player) || player.GetEquippedWeapon() != weaponBase || GardenOfEden.GetNthItemIsEquipped(player, itemIndex) != 1
        return
    endif
    int handle = GardenOfEden3.GetNthItemHandle(player, itemIndex)
    GardenOfEden3:InventoryItemHandle tracked = GardenOfEden3.GetItemByHandle(handle)
    if tracked.owner != player || tracked.itemindex != itemIndex
        Debug.Trace("PSMagnifier: switch aborted; exact instance could not be tracked.")
        return
    endif
    ; Capture before any OMOD mutation or equipment rebuild.
    Ammo ammoForm = GardenOfEden.GetEquippedWeaponAmmo(player)
    int ammoBefore = GardenOfEden.GetEquippedWeaponLoadedAmmoCount(player)
    int totalBefore = player.GetItemCount(ammoForm)
    if !ammoForm || ammoBefore < 0 || totalBefore < ammoBefore || generation != Session
        return
    endif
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
        RefreshEquippedInstance(player, handle, weaponBase, ammoBefore, ammoForm, totalBefore, generation)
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
    ; Updating inventory data alone leaves the equipped 3D on its cached optic.
    ; Rebuild through the exact saved item handle, never by the weapon's base.
    bool refreshed = RefreshEquippedInstance(player, handle, weaponBase, ammoBefore, ammoForm, totalBefore, generation)
    bool zoomApplied = false
    if valid && refreshed
        zoomApplied = ApplyOpticZoom(player, handle, weaponBase, newMod, generation)
    endif
    ; The guarded refresh removes only the engine's silent magazine refill.
    LastSwitch = Utility.GetCurrentRealTime()
    if valid
        Debug.Trace("PSMagnifier: switched " + oldMod + " -> " + newMod + "; exact-instance refresh=" + refreshed + "; live zoom applied=" + zoomApplied)
    endif
EndFunction

bool Function RefreshEquippedInstance(Actor player, int handle, Weapon weaponBase, int ammoBefore, Ammo ammoForm, int totalBefore, int generation)
    if generation != Session
        return false
    endif
    GardenOfEden3:InventoryItemHandle item = GardenOfEden3.GetItemByHandle(handle)
    if item.owner != player || item.itemindex < 1
        Debug.Trace("PSMagnifier: refresh skipped; instance handle unavailable.")
        return false
    endif
    if player.GetEquippedWeapon() != weaponBase || GardenOfEden.GetNthItemIsEquipped(player, item.itemindex) != 1
        Debug.Trace("PSMagnifier: refresh deferred; player changed weapons.")
        return false
    endif
    bool drawn = player.IsWeaponDrawn()
    bool locked = GardenOfEden.GetNthItemIsEquipStateLocked(player, item.itemindex) == 1
    ; This native can return false after queuing an effective unequip. Never
    ; treat its return value as proof that no equipment state was changed.
    bool unequipResult = GardenOfEden.UnequipNthItem(player, item.itemindex, false, locked)
    Utility.Wait(0.1)
    if generation != Session
        return false
    endif
    item = GardenOfEden3.GetItemByHandle(handle)
    if item.owner != player || item.itemindex < 1
        Debug.Trace("PSMagnifier: instance handle lost during unequip.")
        return false
    endif
    bool updated = GardenOfEden3.UpdateInventoryItemData(player, item.itemindex)
    item = GardenOfEden3.GetItemByHandle(handle)
    if item.owner != player || item.itemindex < 1
        Debug.Trace("PSMagnifier: instance handle lost during data refresh.")
        return false
    endif
    ; Always issue the matching reequip, including when unequip returned false.
    ; The API's boolean results are diagnostic only; equipment is verified using
    ; the tracked instance after the engine has processed its equipment queue.
    bool equipResult = false
    int attempts = 0
    while attempts < 4
        if generation != Session
            return false
        endif
        if HasOtherEquippedWeapon(player, handle)
            Debug.Trace("PSMagnifier: another weapon was selected; leaving it equipped.")
            return false
        endif
        item = GardenOfEden3.GetItemByHandle(handle)
        if item.owner != player || item.itemindex < 1
            Debug.Trace("PSMagnifier: instance handle unavailable during restoration.")
            return false
        endif
        equipResult = GardenOfEden.EquipNthItem(player, item.itemindex, false, locked)
        Utility.Wait(0.1)
        if generation != Session
            return false
        endif
        item = GardenOfEden3.GetItemByHandle(handle)
        if item.owner == player && item.itemindex > 0
            if GardenOfEden.GetNthItemIsEquipped(player, item.itemindex) == 1 && player.GetEquippedWeapon() == weaponBase
                if drawn
                    player.DrawWeapon()
                endif
                bool magazinePreserved = PreserveMagazineWithRetry(player, handle, weaponBase, ammoBefore, ammoForm, totalBefore, generation)
                Debug.Trace("PSMagnifier: exact-instance restoration verified; unequip result=" + unequipResult + ", equip result=" + equipResult + ", data rebuilt=" + updated + "; loaded ammo before=" + ammoBefore + ", after=" + GardenOfEden.GetEquippedWeaponLoadedAmmoCount(player))
                return true
            endif
        endif
        attempts += 1
    endwhile
    Debug.Trace("PSMagnifier: exact-instance restoration did not complete; controls paused for this session.")
    Ready = false
    Debug.Notification("Magnifier refresh could not restore the weapon. Equip it from inventory.")
    return false
EndFunction

bool Function HasOtherEquippedWeapon(Actor player, int targetHandle)
    Weapon current = player.GetEquippedWeapon()
    if !current
        return false
    endif
    ; An unarmed fallback is not a different inventory weapon selected by the
    ; player. Only yield to another positively identified equipped instance.
    int[] equipped = GardenOfEden.GetEquippedItemIndexes(player)
    int i = 0
    while i < equipped.Length
        if GardenOfEden.GetNthItemFormID(player, equipped[i]) == current.GetFormID()
            if GardenOfEden.GetNthItemIsEquipped(player, equipped[i]) == 1 && GardenOfEden3.GetNthItemHandle(player, equipped[i]) != targetHandle
                return true
            endif
        endif
        i += 1
    endwhile
    return false
EndFunction

bool Function ApplyOpticZoom(Actor player, int handle, Weapon weaponBase, ObjectMod optic, int generation)
    ; The F4SE getter returns zero for these Set-Float values. Use the build's
    ; hash-validated lookup extracted directly from the winning plugin records.
    float zoom = AuthoredOpticZoom(optic)
    if zoom < 0.5 || zoom > 10.0
        Debug.Trace("PSMagnifier: unsupported authored zoom=" + zoom)
        return false
    endif
    ; Private compatibility request handled by the hash-verified Side Aim bridge.
    int request = 100000 + ((zoom * 1000.0 + 0.5) as int)
    Debug.Trace("PSMagnifier: requesting authored zoom=" + zoom + "; bridge request=" + request)
    int attempts = 0
    while attempts < 4
        if generation != Session
            return false
        endif
        GardenOfEden3:InventoryItemHandle item = GardenOfEden3.GetItemByHandle(handle)
        if item.owner != player || item.itemindex < 1 || player.GetEquippedWeapon() != weaponBase
            return false
        endif
        if GardenOfEden.GetNthItemIsEquipped(player, item.itemindex) != 1 || GardenOfEden.GetNthItemHasMod(player, item.itemindex, optic) != 1
            return false
        endif
        if SideAim:SideAim.ChangeZoomData(request)
            Debug.Trace("PSMagnifier: private live zoom/cache synchronized to " + zoom)
            int eyeRequest = AuthoredEyeReliefRequest(optic)
            if eyeRequest < 0
                return true
            endif
            if SideAim:SideAim.ChangeZoomData(eyeRequest)
                Debug.Trace("PSMagnifier: original ADS camera distance restored; optic=" + optic + "; request=" + eyeRequest)
                return true
            endif
        endif
        Utility.Wait(0.1)
        attempts += 1
    endwhile
    Debug.Trace("PSMagnifier: live zoom bridge rejected unavailable/shared camera data; no global FOV changed.")
    return false
EndFunction

bool Function PreserveMagazineWithRetry(Actor player, int handle, Weapon weaponBase, int ammoBefore, Ammo ammoForm, int totalBefore, int generation)
    int attempts = 0
    while attempts < 4
        if PreserveMagazine(player, handle, weaponBase, ammoBefore, ammoForm, totalBefore, generation)
            return true
        endif
        ; Retry only a transient native/equipment rejection. A shot, reload,
        ; changed total or a new save must never be compensated for later.
        if generation != Session || player.GetItemCount(ammoForm) != totalBefore || GardenOfEden.GetEquippedWeaponLoadedAmmoCount(player) < ammoBefore || GardenOfEden.IsFiringWeapon(player) || GardenOfEden.IsReloadingWeapon(player)
            return false
        endif
        attempts += 1
        if attempts < 4
            Utility.Wait(0.05)
        endif
    endwhile
    Debug.Trace("PSMagnifier: magazine preservation did not complete after bounded equipment retries.")
    return false
EndFunction

bool Function PreserveMagazine(Actor player, int handle, Weapon weaponBase, int ammoBefore, Ammo ammoForm, int totalBefore, int generation)
    if generation != Session
        return false
    endif
    GardenOfEden3:InventoryItemHandle item = GardenOfEden3.GetItemByHandle(handle)
    if item.owner != player || item.itemindex < 1 || player.GetEquippedWeapon() != weaponBase
        return false
    endif
    if GardenOfEden.GetNthItemIsEquipped(player, item.itemindex) != 1 || GardenOfEden.GetEquippedWeaponAmmo(player) != ammoForm
        return false
    endif
    int current = GardenOfEden.GetEquippedWeaponLoadedAmmoCount(player)
    ; Never add rounds or compensate for inventory consumption. A lower count,
    ; a different weapon/ammo type, or a changed total cancels the correction.
    if ammoBefore < 0 || current < ammoBefore || player.GetItemCount(ammoForm) != totalBefore || GardenOfEden.IsFiringWeapon(player) || GardenOfEden.IsReloadingWeapon(player) || generation != Session
        Debug.Trace("PSMagnifier: magazine correction rejected; state changed during refresh.")
        return false
    endif
    if current > ammoBefore
        ; A native atomic compare/exchange rejects a shot that races this check.
        ; No fighting controls, animation graphs or inventory counts are changed.
        if current > 4095 || ammoBefore > 4095
            return false
        endif
        int request = 536870912 + current * 4096 + ammoBefore
        if !SideAim:SideAim.ChangeZoomData(request)
            Debug.Trace("PSMagnifier: magazine compare/exchange rejected changed equipment or ammo; expected=" + current + "; target=" + ammoBefore)
            return false
        endif
    endif
    int after = GardenOfEden.GetEquippedWeaponLoadedAmmoCount(player)
    bool preserved = after == ammoBefore && player.GetItemCount(ammoForm) == totalBefore
    Debug.Trace("PSMagnifier: magazine preserved=" + preserved + "; before=" + ammoBefore + ", engine refresh=" + current + ", after=" + after + "; ammo inventory=" + totalBefore + " -> " + player.GetItemCount(ammoForm))
    return preserved
EndFunction

; Load-time synchronization updates zoom only. It never rebuilds equipment,
; changes the selected optic, or disables combat input.
Function RefreshLoadedOptic()
    if !Ready || !MCM.GetModSettingBool("PSMagnifier", "bEnabled:General")
        return
    endif
    Actor player = Game.GetPlayer()
    if Busy || !player || !player.Is3DLoaded() || Utility.IsInMenuMode() || GardenOfEden.IsFiringWeapon(player) || GardenOfEden.IsReloadingWeapon(player)
        LoadRetries += 1
        if LoadRetries < 20
            StartTimer(0.5, 101)
        endif
        return
    endif
    if player.IsDead() || player.IsBleedingOut()
        return
    endif
    Weapon weaponBase = player.GetEquippedWeapon()
    if !weaponBase
        return
    endif
    int[] equipped = GardenOfEden.GetEquippedItemIndexes(player)
    int index = -1
    int matches = 0
    int i = 0
    while i < equipped.Length
        if GardenOfEden.GetNthItemFormID(player, equipped[i]) == weaponBase.GetFormID()
            index = equipped[i]
            matches += 1
        endif
        i += 1
    endwhile
    if matches != 1 || index < 1
        return
    endif
    ObjectMod[] mods = GardenOfEden2.GetNthItemMods(player, index)
    ObjectMod optic = None
    matches = 0
    i = 0
    while i < RaisedMods.Length
        if mods.Find(RaisedMods[i]) >= 0
            optic = RaisedMods[i]
            matches += 1
        endif
        if mods.Find(FoldedMods[i]) >= 0
            optic = FoldedMods[i]
            matches += 1
        endif
        i += 1
    endwhile
    if matches != 1
        return
    endif
    int generation = Session
    int handle = GardenOfEden3.GetNthItemHandle(player, index)
    bool zoomApplied = ApplyOpticZoom(player, handle, weaponBase, optic, generation)
    Debug.Trace("PSMagnifier: loaded optic zoom synchronized=" + zoomApplied + "; no equipment rebuild; optic=" + optic)
EndFunction

; BEGIN GENERATED OPTIC ZOOM LOOKUP
float Function AuthoredOpticZoom(ObjectMod optic)
    if optic == Game.GetFormFromFile(0x001F8A, "mk18.esp") as ObjectMod
        return 4.500000
    endif
    if optic == Game.GetFormFromFile(0x000043, "mk18_deluxe.esp") as ObjectMod
        return 1.200000
    endif
    if optic == Game.GetFormFromFile(0x00CE86, "huk_hk416.esp") as ObjectMod
        return 3.000000
    endif
    if optic == Game.GetFormFromFile(0x00D621, "huk_hk416.esp") as ObjectMod
        return 1.250000
    endif
    return -1.0
EndFunction

int Function AuthoredEyeReliefRequest(ObjectMod optic)
    if optic == Game.GetFormFromFile(0x001F8A, "mk18.esp") as ObjectMod
        return 200001
    endif
    if optic == Game.GetFormFromFile(0x000043, "mk18_deluxe.esp") as ObjectMod
        return 200000
    endif
    return -1
EndFunction
; END GENERATED OPTIC ZOOM LOOKUP
