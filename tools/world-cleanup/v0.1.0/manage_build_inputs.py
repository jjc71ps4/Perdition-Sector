"""Prune or restore only this task's copied BA2 build inputs; retain native output."""
from stage_cleanup import ROOT,HERE,BUILD,NAME,sha
from audit_build import inventory
from pathlib import Path
import json,shutil,sys

MANIFEST=HERE/'copied_archive_inputs.json'

def main(action):
    data=(BUILD/'Data').resolve()
    assert data.is_relative_to(Path(r'C:\workspace').resolve()) and data.name=='Data'
    build=json.loads((HERE/'build_manifest.json').read_text());assert (HERE/'installation.json').exists()
    assert sha(HERE/'package'/build['mod']/NAME)==build['plugin_sha256']
    if not MANIFEST.exists():
        assert action=='prune'
        providers={}
        for _,folder in inventory()[0]+[('game',Path(r'C:\_Fallout 4\Data'))]:
            for p in folder.glob('*.ba2'):providers.setdefault(p.name.lower(),p)
        rows=[]
        for p in data.glob('*.ba2'):
            assert p.resolve().is_relative_to(data) and p.is_file()
            source=providers[p.name.lower()];digest=sha(p);assert sha(source)==digest
            rows.append({'name':p.name,'source':str(source),'sha256':digest,'bytes':p.stat().st_size})
        MANIFEST.write_text(json.dumps({'inputs':rows,'pruned':False},indent=2))
    manifest=json.loads(MANIFEST.read_text());changed=0;total=0
    for row in manifest['inputs']:
        p=data/row['name'];assert p.resolve().is_relative_to(data) and p.suffix.lower()=='.ba2'
        if action=='prune':
            if p.exists():
                assert sha(p)==row['sha256'];p.unlink();changed+=1;total+=row['bytes']
        elif action=='restore':
            if not p.exists():
                source=Path(row['source']);assert sha(source)==row['sha256'],'Original input changed: '+str(source)
                shutil.copy2(source,p);assert sha(p)==row['sha256'];changed+=1;total+=row['bytes']
        else:raise ValueError(action)
    manifest['pruned']=action=='prune';MANIFEST.write_text(json.dumps(manifest,indent=2))
    print(action,changed,'copied archive inputs;',total,'bytes. Original source archives and generated output preserved.')

if __name__=='__main__':main(sys.argv[1])
