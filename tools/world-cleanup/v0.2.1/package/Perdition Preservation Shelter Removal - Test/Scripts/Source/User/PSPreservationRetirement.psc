Scriptname PSPreservationRetirement extends Quest
int NextShelter = 0
int VerifyShelter = 0
int StillActive = 0

Event OnInit()
    StartTimer(1.0, 100)
EndEvent
Event OnQuestInit()
    StartTimer(1.0, 100)
EndEvent
Event Actor.OnPlayerLoadGame(Actor sender)
    CancelTimer(101)
    CancelTimer(102)
    StartTimer(0.5, 100)
EndEvent
Event OnTimer(int id)
    Actor player = Game.GetPlayer()
    if !player || !player.Is3DLoaded() || Utility.IsInMenuMode()
        StartTimer(0.5, id)
        return
    endif
    if id == 100
        RegisterForRemoteEvent(player, "OnPlayerLoadGame")
        NextShelter = 0
        VerifyShelter = 0
        StillActive = 0
        StartTimer(0.1, 101)
    elseif id == 101
        int stop = NextShelter + 6
        while NextShelter < stop && NextShelter < 42
            ObjectReference shelter = KnownShelter(NextShelter)
            if shelter
                PulowskShelterScript script = shelter as PulowskShelterScript
                if script
                    script.RetireShelter()
                elseif shelter.GetBaseObject() == Game.GetFormFromFile(0x04AA97, "Fallout4.esm") || shelter.GetBaseObject() == Game.GetFormFromFile(0x184FD0, "Fallout4.esm")
                    shelter.BlockActivation(true)
                    shelter.DisableNoWait()
                endif
            endif
            NextShelter += 1
        endwhile
        if NextShelter < 42
            StartTimer(0.1, 101)
        else
            StartTimer(0.5, 102)
        endif
    elseif id == 102
        int verifyStop = VerifyShelter + 6
        while VerifyShelter < verifyStop && VerifyShelter < 42
            ObjectReference verifyRef = KnownShelter(VerifyShelter)
            if verifyRef && !verifyRef.IsDisabled()
                StillActive += 1
                Debug.Trace("PSPreservation: shelter still active after retirement: " + verifyRef)
            endif
            VerifyShelter += 1
        endwhile
        if VerifyShelter < 42
            StartTimer(0.1, 102)
        else
            Debug.Trace("PSPreservation: known shelter verification complete; active remaining=" + StillActive)
        endif
    endif
EndEvent

ObjectReference Function KnownShelter(int index)
    if index == 0
        return Game.GetFormFromFile(0x07271D, "fallout4.esm") as ObjectReference
    endif
    if index == 1
        return Game.GetFormFromFile(0x0FE0E8, "fallout4.esm") as ObjectReference
    endif
    if index == 2
        return Game.GetFormFromFile(0x1431E4, "fallout4.esm") as ObjectReference
    endif
    if index == 3
        return Game.GetFormFromFile(0x1F03C6, "fallout4.esm") as ObjectReference
    endif
    if index == 4
        return Game.GetFormFromFile(0x1F03B6, "fallout4.esm") as ObjectReference
    endif
    if index == 5
        return Game.GetFormFromFile(0x21B8DF, "fallout4.esm") as ObjectReference
    endif
    if index == 6
        return Game.GetFormFromFile(0x1D9673, "fallout4.esm") as ObjectReference
    endif
    if index == 7
        return Game.GetFormFromFile(0x1D9674, "fallout4.esm") as ObjectReference
    endif
    if index == 8
        return Game.GetFormFromFile(0x1D9415, "fallout4.esm") as ObjectReference
    endif
    if index == 9
        return Game.GetFormFromFile(0x075F2A, "fallout4.esm") as ObjectReference
    endif
    if index == 10
        return Game.GetFormFromFile(0x1379B4, "fallout4.esm") as ObjectReference
    endif
    if index == 11
        return Game.GetFormFromFile(0x1379B5, "fallout4.esm") as ObjectReference
    endif
    if index == 12
        return Game.GetFormFromFile(0x16BDE8, "fallout4.esm") as ObjectReference
    endif
    if index == 13
        return Game.GetFormFromFile(0x1379B7, "fallout4.esm") as ObjectReference
    endif
    if index == 14
        return Game.GetFormFromFile(0x1379B6, "fallout4.esm") as ObjectReference
    endif
    if index == 15
        return Game.GetFormFromFile(0x1685E8, "fallout4.esm") as ObjectReference
    endif
    if index == 16
        return Game.GetFormFromFile(0x1F9AC7, "fallout4.esm") as ObjectReference
    endif
    if index == 17
        return Game.GetFormFromFile(0x1F9AC8, "fallout4.esm") as ObjectReference
    endif
    if index == 18
        return Game.GetFormFromFile(0x1F9AC9, "fallout4.esm") as ObjectReference
    endif
    if index == 19
        return Game.GetFormFromFile(0x1F9ACA, "fallout4.esm") as ObjectReference
    endif
    if index == 20
        return Game.GetFormFromFile(0x1F9ACB, "fallout4.esm") as ObjectReference
    endif
    if index == 21
        return Game.GetFormFromFile(0x23255A, "fallout4.esm") as ObjectReference
    endif
    if index == 22
        return Game.GetFormFromFile(0x1CFF37, "fallout4.esm") as ObjectReference
    endif
    if index == 23
        return Game.GetFormFromFile(0x1B0299, "fallout4.esm") as ObjectReference
    endif
    if index == 24
        return Game.GetFormFromFile(0x1D60D0, "fallout4.esm") as ObjectReference
    endif
    if index == 25
        return Game.GetFormFromFile(0x0839B4, "fallout4.esm") as ObjectReference
    endif
    if index == 26
        return Game.GetFormFromFile(0x083A8A, "fallout4.esm") as ObjectReference
    endif
    if index == 27
        return Game.GetFormFromFile(0x2392F8, "fallout4.esm") as ObjectReference
    endif
    if index == 28
        return Game.GetFormFromFile(0x2392F9, "fallout4.esm") as ObjectReference
    endif
    if index == 29
        return Game.GetFormFromFile(0x17CD18, "fallout4.esm") as ObjectReference
    endif
    if index == 30
        return Game.GetFormFromFile(0x17CD19, "fallout4.esm") as ObjectReference
    endif
    if index == 31
        return Game.GetFormFromFile(0x2046FE, "fallout4.esm") as ObjectReference
    endif
    if index == 32
        return Game.GetFormFromFile(0x2046FD, "fallout4.esm") as ObjectReference
    endif
    if index == 33
        return Game.GetFormFromFile(0x1781A1, "fallout4.esm") as ObjectReference
    endif
    if index == 34
        return Game.GetFormFromFile(0x00E79F, "dlccoast.esm") as ObjectReference
    endif
    if index == 35
        return Game.GetFormFromFile(0x02CA40, "dlccoast.esm") as ObjectReference
    endif
    if index == 36
        return Game.GetFormFromFile(0x0294D2, "dlccoast.esm") as ObjectReference
    endif
    if index == 37
        return Game.GetFormFromFile(0x00F51F, "dlccoast.esm") as ObjectReference
    endif
    if index == 38
        return Game.GetFormFromFile(0x00F520, "dlccoast.esm") as ObjectReference
    endif
    if index == 39
        return Game.GetFormFromFile(0x048D25, "dlcnukaworld.esm") as ObjectReference
    endif
    if index == 40
        return Game.GetFormFromFile(0x02011A, "dlcnukaworld.esm") as ObjectReference
    endif
    if index == 41
        return Game.GetFormFromFile(0x020119, "dlcnukaworld.esm") as ObjectReference
    endif
    return None
EndFunction
