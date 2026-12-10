"""Exercise the actual Papyrus magazine guard against isolated engine doubles.

This translates just PreserveMagazine's straight-line/conditional syntax;
the native correction executes the actual compiled x64 bytes.
it does not simulate engine equipment queues, input handling or save loading.
Compile/decompilation and the user's runtime checks remain separate evidence.
"""
from pathlib import Path
from types import SimpleNamespace as NS
import hashlib, json, re, unittest, struct
from verify_zoom_bridge import BridgeTests, CURRENT_INSTANCE

HERE = Path(__file__).resolve().parent
SOURCE = HERE/'package/Scripts/Source/User/PSMagnifierController.psc'


def compile_guard(namespace, name='PreserveMagazine'):
    text = SOURCE.read_text()
    start = text.index('bool Function '+name+'(')
    body = text[start:text.index('EndFunction', start)].splitlines()[1:]
    result = ['def guard(player, handle, weaponBase, ammoBefore, ammoForm, totalBefore, generation):']
    depth = 1
    for line in body:
        line = line.split(';', 1)[0].strip()
        if not line or line.startswith('Debug.Trace('):
            continue
        if line in ['endif','endwhile']:
            depth -= 1
            continue
        line = re.sub(r'^(?:int|bool|GardenOfEden3:InventoryItemHandle)\s+', '', line)
        line = re.sub(r'!(?!=)', 'not ', line).replace('&&', ' and ').replace('||', ' or ')
        line = line.replace('SideAim:SideAim.', 'SideAim.')
        line = re.sub(r'\bfalse\b', 'False', line)
        line = re.sub(r'\btrue\b', 'True', line)
        if line.startswith(('if ','while ')):
            result.append('    '*depth + line + ':')
            depth += 1
        else:
            result.append('    '*depth + line)
    assert depth == 1
    exec(compile('\n'.join(result), str(SOURCE)+':PreserveMagazine', 'exec'), namespace)
    return namespace['guard']


class MagazineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        BridgeTests.setUpClass()

    def fixture(self, before=24, current=30, total=180):
        state = NS(loaded=current, total=total, equipped=1, firing=False,
                   reloading=False, writes=[], race=False, native_rejections=0, native_calls=0)
        weapon, ammo = object(), object()
        player = NS(GetEquippedWeapon=lambda: state.weapon,
                    GetItemCount=lambda form: state.total)
        state.weapon, state.ammo = weapon, ammo
        tracked = NS(owner=player, itemindex=7)

        bridge=BridgeTests()
        bridge.setUp()
        self.addCleanup(bridge.tearDown)

        def native(request):
            state.native_calls+=1
            if state.native_rejections:
                bridge.setptr(CURRENT_INSTANCE,bridge.instance+0x200)
                state.native_rejections-=1
            else:
                bridge.setptr(CURRENT_INSTANCE,bridge.instance)
            expected=(request>>12)&4095
            desired=request&4095
            self.assertLess(desired,expected)
            value=state.loaded-1 if state.race else state.loaded
            if state.race:state.total-=1
            bridge.put(bridge.ammo+0x18,struct.pack('<I',value))
            ok=bridge.native(None,request)
            state.loaded=struct.unpack('<I',bridge.blob(bridge.ammo+0x18,4))[0]
            if ok:state.writes.append(desired)
            return ok

        env = dict(Session=2, SideAim=NS(ChangeZoomData=native),
                   GardenOfEden3=NS(GetItemByHandle=lambda handle: tracked),
                   GardenOfEden=NS(GetNthItemIsEquipped=lambda actor, index: state.equipped,
                                   GetEquippedWeaponAmmo=lambda actor: state.ammo,
                                   GetEquippedWeaponLoadedAmmoCount=lambda actor: state.loaded,
                                   IsFiringWeapon=lambda actor: state.firing,
                                   IsReloadingWeapon=lambda actor: state.reloading))
        guard = compile_guard(env)
        env['PreserveMagazine']=guard
        call = lambda: guard(player, 123, weapon, before, ammo, total, 2)
        return state, tracked, env, call

    def test_partial_empty_and_no_reserve(self):
        for before, current, total in [(24,30,180),(27,30,180),(1,30,180),
                                       (0,30,180),(0,0,0),(24,24,24),(24,30,24)]:
            with self.subTest(before=before, current=current, total=total):
                state, _, _, call = self.fixture(before,current,total)
                self.assertTrue(call())
                self.assertEqual(state.loaded,before)
                self.assertEqual(state.total,total)
                self.assertEqual(state.writes, [before] if current>before else [])

    def test_no_resurrection_of_spent_rounds(self):
        state, _, _, call = self.fixture(24,23)
        self.assertFalse(call())
        self.assertEqual(state.loaded,23)
        self.assertEqual(state.writes,[])

    def test_changed_identity_inventory_input_and_session(self):
        cases = ['other_owner','missing_handle','other_weapon','other_ammo',
                 'unequipped','total_changed','firing','reloading',
                 'new_save']
        for case in cases:
            with self.subTest(case=case):
                state, tracked, env, call = self.fixture()
                if case=='other_owner': tracked.owner=object()
                elif case=='missing_handle': tracked.itemindex=-1
                elif case=='other_weapon': state.weapon=object()
                elif case=='other_ammo': state.ammo=object()
                elif case=='unequipped': state.equipped=0
                elif case=='total_changed': state.total-=1
                elif case=='firing': state.firing=True
                elif case=='reloading': state.reloading=True
                elif case=='new_save': env['Session']+=1
                self.assertFalse(call())
                self.assertEqual(state.writes,[])

    def test_compiled_structure_and_unchanged_bridge(self):
        source=SOURCE.read_text()
        code=(HERE/'decompiled/PSMagnifierController.psc').read_text().lower()
        self.assertNotIn('setequippedweaponloadedammocount',code)
        self.assertNotIn('inputenablelayer.create',code)
        self.assertNotIn('enablefighting(',code)
        for term in ['preservemagazine',
                     'refreshloadedoptic','canceltimer(101)','sideaim:sideaim.changezoomdata(request)']:
            self.assertIn(term,code)
        for term in ['.additem(','.removeitem(','.dropnthitem(','.equipitem(',
                     'getpropertymodifiers','setgamesettingfloat','setini']:
            self.assertNotIn(term,code)
        load=source[source.index('Function RefreshLoadedOptic()'):source.index('; BEGIN GENERATED')]
        self.assertNotIn('AttachModToNthItem',load)
        self.assertNotIn('RemoveModFromNthItem',load)
        self.assertNotIn('RefreshEquippedInstance',load)
        self.assertNotIn('UpdateInventoryItemData',load)
        accepted=(HERE.parent/'v0.1.4/package/Scripts/Source/User/PSMagnifierController.psc').read_text()
        def refresh_calls(text):
            a=text.index('bool Function RefreshEquippedInstance(')
            b=text.index('EndFunction',a)
            return re.findall(r'(UnequipNthItem|EquipNthItem|UpdateInventoryItemData|DrawWeapon|Utility\.Wait)\(',text[a:b])
        self.assertEqual(refresh_calls(source),refresh_calls(accepted))
        expected=json.loads((HERE/'native_manifest.json').read_text())['sha256']
        self.assertEqual(hashlib.sha256((HERE/'package/F4SE/Plugins/SideAimAni.dll').read_bytes()).hexdigest(),expected)


    def test_shot_racing_the_native_call_is_not_restored(self):
        state, _, _, call = self.fixture(24,30)
        state.race=True
        self.assertFalse(call())
        self.assertEqual(state.loaded,29)
        self.assertEqual(state.writes,[])

    def test_retry_handles_equipment_readiness(self):
        state,_,env,_=self.fixture(26,30)
        state.native_rejections=1;waits=[]
        env['Utility']=NS(Wait=lambda delay:waits.append(delay))
        guard=compile_guard(env,'PreserveMagazineWithRetry')
        # Use the same argument identities as the actual helper calls.
        player=env['GardenOfEden3'].GetItemByHandle(123).owner
        self.assertTrue(guard(player,123,state.weapon,26,state.ammo,180,2))
        self.assertEqual(state.loaded,26)
        self.assertEqual(state.writes,[26])
        self.assertEqual(waits,[0.05])
        self.assertEqual(state.native_calls,2)

    def test_retry_is_bounded(self):
        state,_,env,_=self.fixture(26,30)
        state.native_rejections=10;waits=[]
        env['Utility']=NS(Wait=lambda delay:waits.append(delay))
        guard=compile_guard(env,'PreserveMagazineWithRetry')
        player=env['GardenOfEden3'].GetItemByHandle(123).owner
        self.assertFalse(guard(player,123,state.weapon,26,state.ammo,180,2))
        self.assertEqual(state.native_calls,4)
        self.assertEqual(waits,[0.05]*3)
        self.assertEqual(state.loaded,30)
        self.assertEqual(state.writes,[])

    def test_retry_does_not_compensate_for_a_racing_shot(self):
        state,_,env,_=self.fixture(26,30)
        state.race=True;waits=[]
        env['Utility']=NS(Wait=lambda delay:waits.append(delay))
        guard=compile_guard(env,'PreserveMagazineWithRetry')
        player=env['GardenOfEden3'].GetItemByHandle(123).owner
        self.assertFalse(guard(player,123,state.weapon,26,state.ammo,180,2))
        self.assertEqual(state.loaded,29)
        self.assertEqual(state.total,179)
        self.assertEqual(state.writes,[])
        self.assertEqual(waits,[])

if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(MagazineTests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    report=dict(passed=result.wasSuccessful(),tests_run=result.testsRun,
                partial_empty_no_reserve_cases=7,state_change_rejections=9,
                actual_source_helper_exercised=True,actual_native_bytes_used_for_correction=True,
                source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                pex_sha256=hashlib.sha256((HERE/'package/Scripts/PSMagnifierController.pex').read_bytes()).hexdigest(),
                engine_queue_and_load_runtime_tested=False)
    (HERE/'magazine_validation.json').write_text(json.dumps(report,indent=2))
    raise SystemExit(0 if result.wasSuccessful() else 1)
