Scriptname PulowskShelterScript extends ObjectReference
; Preserve the vanilla property/variable layout so existing saves can retire
; lights previously created by this same script. Never create a replacement.
Quest Property DNMasterQuest Auto Const
Scene Property PulowskiShelterScene01 Auto Const
ReferenceAlias Property Alias_Pulowski_Shelter Auto Const
Light Property InteriorLight Auto Const
ObjectReference myLight

Function ClearShelterEffects()
    if myLight && InteriorLight && myLight.GetBaseObject() == InteriorLight
        myLight.DisableNoWait()
    endif
    ObjectReference linkedLight = GetLinkedRef()
    if linkedLight && linkedLight != myLight && InteriorLight && linkedLight.GetBaseObject() == InteriorLight
        linkedLight.DisableNoWait()
    endif
    Actor player = Game.GetPlayer()
    if player
        UnregisterForDistanceEvents(self, player)
    endif
    if Alias_Pulowski_Shelter && Alias_Pulowski_Shelter.GetRef() == self
        if PulowskiShelterScene01 && PulowskiShelterScene01.IsPlaying()
            PulowskiShelterScene01.Stop()
        endif
        Alias_Pulowski_Shelter.Clear()
    endif
EndFunction

Function RetireShelter()
    ClearShelterEffects()
    BlockActivation(true)
    DisableNoWait()
EndFunction

Event OnInit()
    RetireShelter()
EndEvent
Event OnLoad()
    RetireShelter()
EndEvent
Event OnUnload()
    ClearShelterEffects()
EndEvent
Event OnActivate(ObjectReference actionRef)
    RetireShelter()
EndEvent
Event OnOpen(ObjectReference actionRef)
    RetireShelter()
EndEvent
Event OnDistanceLessThan(ObjectReference object1, ObjectReference object2, float distance)
    RetireShelter()
EndEvent
Event OnDistanceGreaterThan(ObjectReference object1, ObjectReference object2, float distance)
    RetireShelter()
EndEvent
