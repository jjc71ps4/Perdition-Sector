"""Verify the exact parent exception and preservation of baked world data."""
from pathlib import Path
from collections import Counter
import hashlib,json,struct,sys,unittest
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PACKAGE=HERE/'package/Perdition Preservation Shelter Removal - Test'
sys.path.insert(1,str(HERE.parent/'v0.1.0'))
from plugin_io import read_raw

class ParentFixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=json.loads((HERE/'parent_fix_manifest.json').read_text())
        cls.records=list(read_raw(PACKAGE/'PSShelterParentFix.esp',{'REFR','CELL','WRLD','QUST'}))

    def test_only_two_doors_detached_and_parent_not_overridden(self):
        refs={r['key']:r for r in self.records if r['sig']=='REFR'}
        self.assertEqual(set(refs),{'fallout4.esm:2392F8','fallout4.esm:2392F9'})
        self.assertNotIn('fallout4.esm:187965',{r['key'] for r in self.records})
        source={r['key']:r for r in read_raw(Path(self.manifest['source_paths']['Fallout4.esm']),{'REFR'}) if r['key'] in refs}
        for key,r in refs.items():
            self.assertNotIn('XESP',r['d'])
            self.assertEqual(r['flags'],source[key]['flags']|0x800)
            self.assertEqual(r['fields'],[(t,v) for t,v in source[key]['fields'] if t!='XESP'])
            self.assertEqual(r['cell'],'fallout4.esm:00E427')
            self.assertEqual(r['world'],'fallout4.esm:00003C')
            self.assertEqual(struct.unpack_from('<I',source[key]['d']['XESP'])[0],0x187965)

    def test_geometry_metadata_and_other_forms_unchanged(self):
        self.assertEqual(Counter(r['sig'] for r in self.records),Counter({'TES4':1,'WRLD':1,'CELL':1,'REFR':2}))
        cell=next(r for r in self.records if r['sig']=='CELL')
        world=next(r for r in self.records if r['sig']=='WRLD')
        self.assertEqual(hashlib.sha256(cell['blob']).hexdigest(),self.manifest['cell_blob_sha256'])
        self.assertEqual(hashlib.sha256(world['blob']).hexdigest(),self.manifest['world_blob_sha256'])
        self.assertFalse(any(p.suffix.lower() in {'.nif','.uvd','.hkx'} for p in PACKAGE.rglob('*')))
        old=ROOT/'Development/WorldCleanup/v0.2.0/package/Perdition Preservation Shelter Removal - Test'
        for rel in ['PSPreservationRemoval.esp','Seq/PSPreservationRemoval.seq','Scripts/PulowskShelterScript.pex','Scripts/Source/User/PulowskShelterScript.psc']:
            self.assertEqual((PACKAGE/rel).read_bytes(),(old/rel).read_bytes())

    def test_all_known_parent_cases_and_runtime_verification_covered(self):
        audit=json.loads((HERE.parent/'v0.2.0/world_audit.json').read_text())
        expected={r['key'] for r in audit['shelters'] if r['enable_parent'] and not r['flags']&(0x20|0x800)}
        self.assertEqual(expected,{r['ref'] for r in self.manifest['refs']})
        code=(HERE/'decompiled/PSPreservationRetirement.psc').read_text().lower()
        self.assertIn('isdisabled()',code)
        self.assertIn('active remaining=',code)
        self.assertIn('canceltimer(102)',code)
        self.assertNotIn('known shelter cleanup complete;',code)
        self.assertEqual(hashlib.sha256((PACKAGE/'PSShelterParentFix.esp').read_bytes()).hexdigest(),self.manifest['plugin_sha256'])

if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ParentFixTests))
    report={'passed':result.wasSuccessful(),'tests':result.testsRun,
            'plugin_sha256':hashlib.sha256((PACKAGE/'PSShelterParentFix.esp').read_bytes()).hexdigest(),
            'runtime_tested':False}
    (HERE/'parent_fix_validation.json').write_text(json.dumps(report,indent=2))
    raise SystemExit(0 if result.wasSuccessful() else 1)
