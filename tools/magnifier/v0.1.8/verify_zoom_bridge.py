"""Execute the actual bridge bytes with isolated mock objects, never Fallout."""
from pathlib import Path
import ctypes as C, hashlib, json, struct, unittest
import pefile
from build_zoom_bridge import *

class BridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=json.loads((HERE/'native_manifest.json').read_text())
        cls.base=pefile.PE(str(BASELINE))
        cls.patched=pefile.PE(str(HERE/'package/F4SE/Plugins/SideAimAni.dll'))

    def test_baseline_and_existing_sections(self):
        self.assertEqual(hashlib.sha256(BASELINE.read_bytes()).hexdigest(),EXPECTED)
        for sec in self.base.sections:
            before=bytearray(sec.get_data())
            after=bytearray(self.patched.get_data(sec.VirtualAddress,len(before)))
            offset=ENTRY-sec.VirtualAddress
            if 0<=offset<len(before):
                self.assertEqual(after[offset:offset+7],bytes.fromhex(self.manifest['entry_after']))
                after[offset:offset+7]=before[offset:offset+7]
            self.assertEqual(before,after,sec.Name)

    def test_pe_interfaces_and_leaf_permissions(self):
        code,data=assemble(self.manifest['code_rva'],self.manifest['data_rva'],self.manifest['previous_entry'])
        self.assertEqual(self.patched.get_data(self.manifest['code_rva'],len(code)),code)
        self.assertEqual(self.patched.get_data(self.manifest['data_rva'],len(data)),data)
        def imports(p):return [(d.dll,[(x.name,x.ordinal) for x in d.imports]) for d in p.DIRECTORY_ENTRY_IMPORT]
        def exports(p):return [(x.name,x.address,x.ordinal) for x in p.DIRECTORY_ENTRY_EXPORT.symbols]
        self.assertEqual(imports(self.base),imports(self.patched))
        self.assertEqual(exports(self.base),exports(self.patched))
        self.assertEqual(self.base.get_data(0x9D000,0x1000),self.patched.get_data(0x9D000,0x1000))
        for i in [3,5]:
            self.assertEqual(self.base.OPTIONAL_HEADER.DATA_DIRECTORY[i].VirtualAddress,
                             self.patched.OPTIONAL_HEADER.DATA_DIRECTORY[i].VirtualAddress)
            self.assertEqual(self.base.OPTIONAL_HEADER.DATA_DIRECTORY[i].Size,
                             self.patched.OPTIONAL_HEADER.DATA_DIRECTORY[i].Size)
        self.assertTrue(self.patched.verify_checksum())
        self.assertEqual(self.patched.sections[-2].Characteristics,0x60000020)
        self.assertEqual(self.patched.sections[-1].Characteristics,0x40000040)

    def setUp(self):
        k=C.WinDLL('kernel32',use_last_error=True)
        k.VirtualAlloc.argtypes=[C.c_void_p,C.c_size_t,C.c_ulong,C.c_ulong]
        k.VirtualAlloc.restype=C.c_void_p
        k.VirtualFree.argtypes=[C.c_void_p,C.c_size_t,C.c_ulong]
        self.k=k
        self.address=k.VirtualAlloc(None,0x200000,0x3000,0x40)
        if not self.address:raise C.WinError(C.get_last_error())
        m=self.manifest
        code,data=assemble(m['code_rva'],m['data_rva'],m['previous_entry'])
        self.put(m['code_rva'],code);self.put(m['data_rva'],data)
        # The previous accepted entry is replaced only in this isolated mapping
        # with a mock that records the unchanged incoming tag/argument.
        c=Code(m['previous_entry'])
        c.rip('48890d',0x100000);c.rip('8915',0x100008)
        c.emit('b82a000000c3')
        self.put(m['previous_entry'],c.finish())
        self.native=C.WINFUNCTYPE(C.c_uint32,C.c_void_p,C.c_int)(self.address+m['code_rva'])
        self.fixture()

    def tearDown(self):
        if not self.k.VirtualFree(self.address,0,0x8000):raise C.WinError(C.get_last_error())

    def put(self,rva,data):C.memmove(self.address+rva,data,len(data))
    def u64(self,rva):return C.c_uint64.from_address(self.address+rva).value
    def setptr(self,rva,target):self.put(rva,struct.pack('<Q',0 if target is None else self.address+target))
    def f32(self,rva):return C.c_float.from_address(self.address+rva).value
    def setfloat(self,rva,value):self.put(rva,struct.pack('<f',value))
    def blob(self,rva,size):return C.string_at(self.address+rva,size)

    def fixture(self):
        self.put(0x110000,b'\0'*0x6000)
        self.player=0x110000;self.process=0x110400;self.middle=0x110500
        self.equip=0x110900;self.weapon=0x111000;self.instance=0x112000
        self.zoom=0x113000;self.basezoom=0x114000
        self.ammo=0x115000
        self.setptr(PLAYER,self.player)
        self.setptr(self.player+0x300,self.process)
        self.setptr(self.process+8,self.middle)
        self.setptr(self.middle+0x288,self.equip)
        self.put(self.middle+0x298,struct.pack('<I',1))
        self.setptr(self.equip,self.weapon)
        self.put(self.weapon+0x1A,b'\x2b')
        self.setptr(self.weapon+0x228,self.basezoom)
        self.setptr(self.equip+8,self.instance)
        self.setptr(self.equip+0x20,self.ammo)
        self.put(self.ammo+0x18,struct.pack('<I',30))
        self.put(self.instance+0x137,b'\x09')
        self.setptr(self.instance+0x90,self.zoom)
        self.setptr(CURRENT_INSTANCE,self.instance)
        self.put(SIDE_STATE,struct.pack('<I',0))
        for p in [self.zoom+0x20,NORMAL_FOV,ACTIVE_FOV,SAVED_FOV]:self.setfloat(p,1.2)
        self.setfloat(self.basezoom+0x20,9.0)
        self.put(self.instance+0x130,struct.pack('<HH',30,25))
        self.put(self.zoom+0x2c,struct.pack('<fff',0.1,-15.0,1.5))
        self.put(NORMAL_FOV+4,struct.pack('<fff',0.1,-15.0,1.5))

    def test_existing_native_requests_forward_unchanged(self):
        for arg in [-1,0,1,2,100000,110001]:
            tag=0x123456789AB
            self.assertEqual(self.native(tag,arg),42)
            self.assertEqual(self.u64(0x100000),tag)
            self.assertEqual(C.c_int.from_address(self.address+0x100008).value,arg)

    def test_repeated_zoom_changes_preserve_other_instance_fields(self):
        original=self.blob(self.instance,0x138)
        cam=self.blob(self.zoom+0x2c,12)
        normal_cam=self.blob(NORMAL_FOV+4,12)
        for value in [4.5,1.2,3.0,1.25,4.5,1.2,0.5,10.0]:
            self.assertEqual(self.native(None,100000+round(value*1000)),1)
            for p in [self.zoom+0x20,NORMAL_FOV,ACTIVE_FOV,SAVED_FOV]:
                self.assertAlmostEqual(self.f32(p),value,places=5)
            self.assertEqual(self.blob(self.instance,0x138),original)
            self.assertEqual(self.blob(self.zoom+0x2c,12),cam)
            self.assertEqual(self.blob(NORMAL_FOV+4,12),normal_cam)
            self.assertAlmostEqual(self.f32(self.basezoom+0x20),9.0)

    def test_canted_aim_keeps_its_own_active_zoom(self):
        self.put(SIDE_STATE,struct.pack('<I',1))
        self.setfloat(ACTIVE_FOV,1.5);self.setfloat(self.zoom+0x20,1.5)
        self.assertEqual(self.native(None,104500),1)
        self.assertAlmostEqual(self.f32(NORMAL_FOV),4.5,places=5)
        self.assertAlmostEqual(self.f32(SAVED_FOV),4.5,places=5)
        self.assertAlmostEqual(self.f32(ACTIVE_FOV),1.5,places=5)
        self.assertAlmostEqual(self.f32(self.zoom+0x20),1.5,places=5)

    def test_original_mk18_eye_distance_changes_only_y_fields(self):
        targets=[self.zoom+0x30,NORMAL_FOV+8,ACTIVE_FOV+8,SAVED_FOV+16]
        # A save/equip can begin with the other state's cached camera distance.
        for request,desired in [(200000,0.0),(200001,-15.0),(200000,0.0)]:
            with self.subTest(request=request):
                before=bytearray(self.blob(0x90000,0x87000))
                self.assertEqual(self.native(None,request),1)
                after=bytearray(self.blob(0x90000,0x87000))
                for target in targets:
                    self.assertAlmostEqual(self.f32(target),desired)
                    offset=target-0x90000
                    after[offset:offset+4]=before[offset:offset+4]
                self.assertEqual(before,after,'eye relief may change only the four Y fields')

    def test_eye_distance_preserves_active_canted_camera(self):
        self.put(SIDE_STATE,struct.pack('<I',1))
        self.setfloat(self.zoom+0x30,7.25);self.setfloat(ACTIVE_FOV+8,7.25)
        for request,desired in [(200000,0.0),(200001,-15.0)]:
            self.assertEqual(self.native(None,request),1)
            self.assertAlmostEqual(self.f32(NORMAL_FOV+8),desired)
            self.assertAlmostEqual(self.f32(SAVED_FOV+16),desired)
            self.assertAlmostEqual(self.f32(ACTIVE_FOV+8),7.25)
            self.assertAlmostEqual(self.f32(self.zoom+0x30),7.25)

    def test_invalid_or_shared_targets_do_not_write_any_zoom(self):
        cases=[('no player',lambda:self.setptr(PLAYER,None)),
               ('no process',lambda:self.setptr(self.player+0x300,None)),
               ('no middle',lambda:self.setptr(self.process+8,None)),
               ('empty equipment',lambda:self.put(self.middle+0x298,b'\0'*4)),
               ('no entries',lambda:self.setptr(self.middle+0x288,None)),
               ('no item',lambda:self.setptr(self.equip,None)),
               ('wrong item type',lambda:self.put(self.weapon+0x1a,b'\x00')),
               ('no instance',lambda:self.setptr(self.equip+8,None)),
               ('base instance',lambda:self.setptr(self.equip+8,self.weapon+0x198)),
               ('not gun',lambda:self.put(self.instance+0x137,b'\x00')),
               ('different cached instance',lambda:self.setptr(CURRENT_INSTANCE,self.instance+0x200)),
               ('no zoom',lambda:self.setptr(self.instance+0x90,None)),
               ('base zoom alias',lambda:self.setptr(self.instance+0x90,self.basezoom)),
               ('invalid side state',lambda:self.put(SIDE_STATE,struct.pack('<I',2)))]
        for label,change in cases:
            with self.subTest(label=label):
                self.fixture();change()
                fields=[self.zoom+0x20,NORMAL_FOV,ACTIVE_FOV,SAVED_FOV,self.basezoom+0x20,
                        self.zoom+0x30,NORMAL_FOV+8,ACTIVE_FOV+8,SAVED_FOV+16]
                before=[self.blob(p,4) for p in fields]
                self.assertEqual(self.native(None,104500),0)
                self.assertEqual(self.native(None,200000),0)
                self.assertEqual(self.native(None,200001),0)
                after=[self.blob(p,4) for p in fields]
                self.assertEqual(before,after)

    def test_atomic_ammo_decrease_writes_only_loaded_count(self):
        for expected,desired in [(30,24),(30,27),(30,1),(30,0),(4095,0),(4095,4094)]:
            with self.subTest(expected=expected,desired=desired):
                self.fixture();self.put(self.ammo+0x18,struct.pack('<I',expected))
                before=bytearray(self.blob(0x110000,0x6000))
                request=0x20000000+(expected<<12)+desired
                self.assertEqual(self.native(None,request),1)
                after=bytearray(self.blob(0x110000,0x6000))
                offset=self.ammo+0x18-0x110000
                self.assertEqual(struct.unpack_from('<I',after,offset)[0],desired)
                after[offset:offset+4]=before[offset:offset+4]
                self.assertEqual(before,after,'only the loaded count may change')

    def test_atomic_ammo_rejects_racing_shot_and_increases(self):
        for actual,expected,desired in [(29,30,24),(23,30,24),(30,24,24),
                                        (24,24,25),(24,24,24),(0,0,1),(0,0,0)]:
            with self.subTest(actual=actual,expected=expected,desired=desired):
                self.fixture();self.put(self.ammo+0x18,struct.pack('<I',actual))
                before=self.blob(0x110000,0x6000)
                self.assertEqual(self.native(None,0x20000000+(expected<<12)+desired),0)
                self.assertEqual(self.blob(0x110000,0x6000),before)

    def test_atomic_ammo_rejects_unavailable_or_changed_equipment(self):
        cases=[('no player',lambda:self.setptr(PLAYER,None)),
               ('no process',lambda:self.setptr(self.player+0x300,None)),
               ('no middle',lambda:self.setptr(self.process+8,None)),
               ('no entries',lambda:self.setptr(self.middle+0x288,None)),
               ('empty equipment',lambda:self.put(self.middle+0x298,struct.pack('<I',0))),
               ('no weapon',lambda:self.setptr(self.equip,None)),
               ('non weapon',lambda:self.put(self.weapon+0x1a,b'\x00')),
               ('no instance',lambda:self.setptr(self.equip+8,None)),
               ('base instance',lambda:self.setptr(self.equip+8,self.weapon+0x198)),
               ('not gun',lambda:self.put(self.instance+0x137,b'\x00')),
               ('changed cache',lambda:self.setptr(CURRENT_INSTANCE,self.instance+0x200)),
               ('no ammo data',lambda:self.setptr(self.equip+0x20,None))]
        for label,change in cases:
            with self.subTest(label=label):
                self.fixture();change();before=self.blob(0x110000,0x6000)
                self.assertEqual(self.native(None,0x20000000+(30<<12)+24),0)
                self.assertEqual(self.blob(0x110000,0x6000),before)

    def test_atomic_ammo_allows_other_equipped_entries(self):
        for count in [2,3,4]:
            with self.subTest(count=count):
                self.fixture()
                self.put(self.middle+0x298,struct.pack('<I',count))
                other=self.blob(self.equip+0x28,0x28*(count-1))
                self.assertEqual(self.native(None,0x20000000+(30<<12)+26),1)
                self.assertEqual(struct.unpack('<I',self.blob(self.ammo+0x18,4))[0],26)
                self.assertEqual(self.blob(self.equip+0x28,0x28*(count-1)),other)
        # Extra entries do not allow a mismatched first gun to be changed.
        self.setptr(CURRENT_INSTANCE,self.instance+0x200)
        before=self.blob(self.ammo+0x18,4)
        self.assertEqual(self.native(None,0x20000000+(26<<12)+24),0)
        self.assertEqual(self.blob(self.ammo+0x18,4),before)

if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(BridgeTests))
    report={'native_machine_code_tests':result.testsRun,'zoom_guard_cases':14,
            'eye_relief_guard_cases':28,
            'ammo_valid_cases':9,'ammo_rejection_cases':20,
            'dll_sha256':hashlib.sha256((HERE/'package/F4SE/Plugins/SideAimAni.dll').read_bytes()).hexdigest(),
            'passed':result.wasSuccessful(),'failures':len(result.failures),'errors':len(result.errors),
            'execution':'Isolated mock buffers in Python; no Fallout process accessed',
            'runtime_tested':False}
    (HERE/'native_validation.json').write_text(json.dumps(report,indent=2))
    raise SystemExit(0 if result.wasSuccessful() else 1)
