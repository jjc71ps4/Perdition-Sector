"""Check actual retirement source with reference doubles and compiled structure."""
from pathlib import Path
from types import SimpleNamespace as NS
import hashlib,json,re,sys,unittest
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(1,str(HERE.parent/'v0.1.0'))
from plugin_io import read_raw

PACKAGE=HERE/'package/Perdition Preservation Shelter Removal - Test'
SOURCE=PACKAGE/'Scripts/Source/User/PulowskShelterScript.psc'

def source_function(name,env):
    text=SOURCE.read_text();a=text.index('Function '+name+'(')
    lines=text[a:text.index('EndFunction',a)].splitlines()[1:]
    python=['def '+name+'():'];depth=1
    for line in lines:
        line=line.split(';',1)[0].strip()
        if not line:continue
        if line=='endif':depth-=1;continue
        line=re.sub(r'^(Actor|ObjectReference)\s+','',line)
        line=re.sub(r'!(?!=)','not ',line).replace('&&',' and ').replace('||',' or ')
        line=re.sub(r'\btrue\b','True',line);line=re.sub(r'\bfalse\b','False',line)
        if line.startswith('if '):python.append('    '*depth+line+':');depth+=1
        else:python.append('    '*depth+line)
    assert depth==1
    exec(compile('\n'.join(python),str(SOURCE)+':'+name,'exec'),env)
    return env[name]

class Ref:
    def __init__(self,base=None):self.base=base;self.disabled=0;self.blocked=False
    def GetBaseObject(self):return self.base
    def DisableNoWait(self):self.disabled+=1
    def BlockActivation(self,blocked):self.blocked=blocked

class ShelterTests(unittest.TestCase):
    def fixture(self,own=True,linked=False,alias_self=True,player=True,foreign=False):
        interior=object();other=object();shelter=Ref();light=Ref(other if foreign else interior)
        linked_ref=light if linked else None
        state=NS(stopped=0,cleared=0,unregistered=0)
        def stop():state.stopped+=1
        def clear():state.cleared+=1
        def unregister(*args):state.unregistered+=1
        env=dict(self=shelter,InteriorLight=interior,myLight=light if own else None,
                 GetLinkedRef=lambda:linked_ref,Game=NS(GetPlayer=lambda:object() if player else None),
                 UnregisterForDistanceEvents=unregister,
                 Alias_Pulowski_Shelter=NS(GetRef=lambda:shelter if alias_self else other,Clear=clear),
                 PulowskiShelterScene01=NS(IsPlaying=lambda:True,Stop=stop),
                 BlockActivation=shelter.BlockActivation,DisableNoWait=shelter.DisableNoWait)
        source_function('ClearShelterEffects',env)
        retire=source_function('RetireShelter',env)
        return shelter,light,state,retire

    def test_owned_light_and_ambient_alias_retire(self):
        shelter,light,state,retire=self.fixture()
        retire()
        self.assertEqual(light.disabled,1);self.assertEqual(shelter.disabled,1)
        self.assertTrue(shelter.blocked);self.assertEqual(state.stopped,1)
        self.assertEqual(state.cleared,1)

    def test_linked_dedicated_light_and_duplicate_reference(self):
        for own in [False,True]:
            with self.subTest(own=own):
                _,light,_,retire=self.fixture(own=own,linked=True)
                retire();self.assertEqual(light.disabled,1)

    def test_unrelated_light_and_alias_are_untouched(self):
        shelter,light,state,retire=self.fixture(linked=True,foreign=True,alias_self=False)
        retire();self.assertEqual(light.disabled,0)
        self.assertEqual(state.cleared,0);self.assertEqual(state.stopped,0)
        self.assertEqual(shelter.disabled,1)

    def test_unloaded_player_is_safe(self):
        _,_,state,retire=self.fixture(player=False)
        retire();self.assertEqual(state.unregistered,0)

    def test_compiled_scope_and_saved_variable_layout(self):
        code=(HERE/'decompiled/PulowskShelterScript.psc').read_text().lower()
        old=(ROOT/'overwrite/Scripts/Source/Base/PulowskShelterScript.psc').read_text().lower()
        props=lambda s:set(re.findall(r'\b(quest|scene|referencealias|light)\s+property\s+(\w+)',s))
        self.assertEqual(props(code),props(old))
        self.assertRegex(code,r'objectreference\s+mylight')
        for term in ['placeatme(','.enable(','.delete(','.additem(','.removeitem(',
                     'dnmasterquest.stop(','changearmor','setposition(']:self.assertNotIn(term,code)
        self.assertIn('retireShelter'.lower(),code)
        records=list(read_raw(PACKAGE/'PSPreservationRemoval.esp',{'QUST','WRLD','CELL','REFR','DOOR'}))
        self.assertEqual([r['sig'] for r in records],['TES4','QUST'])

    def test_known_refs_and_baked_geometry_exclusion(self):
        audit=json.loads((HERE.parent/'v0.2.0/world_audit.json').read_text())
        manifest=json.loads((HERE/'shelter_manifest.json').read_text())
        expected={r['key'] for r in audit['shelters'] if not r['flags']&(0x20|0x800)}
        self.assertEqual(set(manifest['known_shelters']),expected)
        self.assertEqual(len(expected),42)
        self.assertTrue(all(not r['optimization_membership']['combined'] and not r['optimization_membership']['visible'] for r in audit['shelters']))
        for rel,digest in manifest['files'].items():
            self.assertEqual(hashlib.sha256((PACKAGE/rel).read_bytes()).hexdigest(),digest)
        utility=(HERE/'decompiled/PSPreservationRetirement.psc').read_text().lower()
        self.assertIn('pulowskshelterscript',utility)
        self.assertIn('retireshelter()',utility)
        self.assertIn('nextshelter < 42',utility)

if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ShelterTests))
    manifest=json.loads((HERE/'shelter_manifest.json').read_text())
    report={'passed':result.wasSuccessful(),'tests':result.testsRun,
            'script_files':manifest['files'],'runtime_tested':False,
            'execution':'Actual source helpers with reference doubles; compiled structure checked independently'}
    (HERE/'shelter_validation.json').write_text(json.dumps(report,indent=2))
    raise SystemExit(0 if result.wasSuccessful() else 1)
